# Edge Schedule-Based Sync Design

## Problem: Why Not Sync All Students?

The old design synced ALL student face embeddings to the edge device and searched
globally across every registered student for every detected face.

**Issues with global sync:**
- 1000+ students → slow HNSW search on every frame
- Cross-class false matches (student from Year 1 matched in Year 4 classroom)
- Wasted memory — Room 001 only has ~45 students, not 1000
- No concept of "who should be here right now"

---

## Solution: Per-Schedule Redis HNSW Indices

Each camera maps to a room. Each room has an active schedule at any given time.
The edge only searches the ~45 students enrolled in that specific class.

```
Camera → Room → Active Schedule → Only those students' faces
```

**Benefits:**
- ~10x faster search (45 students vs 1000+)
- Zero cross-class false matches
- Attendance is tied to the correct schedule automatically
- Offline cache keeps working if cloud goes down

---

## Data Flow

```
Cloud (Flask + PostgreSQL + Redis)
    │
    │  GET /api/schedules/today
    │  GET /api/embeddings/for-schedule/{id}
    │
    ▼
Edge App (Windows PC)
    ├── ScheduleSync         → pulls today's schedules every 30 min
    ├── RoomScheduleMapper   → maps camera_id → room_id → active schedule
    ├── OrganizedEmbeddingSync → downloads embeddings per schedule into local Redis
    ├── CameraWorker         → per camera thread, resolves schedule, searches faces
    └── AttendancePoster     → POST /api/attendance with student_id + schedule_id
```

---

## Per-Schedule Redis Index Structure

```
idx:faces:schedule:{schedule_id}        ← HNSW index (one per active class)
schedule:{schedule_id}:person:{student_id}  ← embedding key inside the index
```

Each index only contains students enrolled in that specific class (year + section match).

---

## Components Changed / Added

### Cloud Backend

#### `routes/scheduling.py` (NEW)
- `GET /api/schedules/today` — returns today's schedules based on day_of_week
- `GET /api/schedules/today/with-extra-sessions` — includes one-off extra classes
- `GET /api/embeddings/for-schedule/<schedule_id>` — returns face embeddings
  filtered to students in that class (year + section), base64 encoded
- `GET /api/server-time` — returns server timestamp for edge clock sync

#### `routes/attendance.py` (CHANGED)
- `POST /api/attendance` now reads `schedule_id` from request body
- Old: auto-detected schedule by current time (wrong if class ran overtime)
- New: uses the explicit `schedule_id` sent by edge; falls back to auto-detect only
  if not provided

#### `services/schedule_embedding_service.py` (NEW)
- `get_today_schedules()` — queries Schedule by day_of_week
- `get_embeddings_for_schedule(schedule_id)` — gets student_ids from Schedule,
  looks up `person:{student_id}` keys in Redis, returns binary embeddings

#### `postgreSQL/models.py` (verified)
- `Student.section` column exists ✅
- `Attendance.schedule_id` foreign key exists ✅

---

### Edge Desktop App

#### `core/sync_schedules.py` (NEW)
- `ScheduleSync` class — background thread
- Fetches today's schedules from `/api/schedules/today` every 30 min
- Caches to SQLite (`schedules_cache.db`) for offline use
- Provides `get_schedules()` method to other components

#### `core/room_scheduler_mapper.py` (NEW)
- `RoomScheduleMapper` class
- `build_mapping(schedules, cameras_config)` — builds:
  - `camera_key → room_id` map (from config.py CAMERAS)
  - `room_id → [schedules]` map (from synced schedules)
- `get_schedule_for_camera(camera_key)` — returns currently active schedule dict
  by checking current time against schedule start_time / end_time
- `get_schedule_id_for_camera(camera_key)` — returns just the int id or None

#### `core/redis_schedule_indices.py` (NEW)
- `ScheduleIndicesManager` class
- `create_schedule_index(schedule_id, num_students)` — creates HNSW index
  `idx:faces:schedule:{id}` with prefix `schedule:{id}:person:`
- `store_embedding_in_schedule(schedule_id, student_id, name, embedding)` — stores
  512-dim float32 embedding under `schedule:{id}:person:{student_id}`
- `search_in_schedule(embedding, schedule_id, threshold=0.40, limit=1)` — FT.SEARCH KNN

#### `core/sync_embeddings_organized.py` (NEW)
- `fetch_embeddings_for_schedule(schedule_id)` — GET /api/embeddings/for-schedule/{id}
- `OrganizedEmbeddingSync` class — background thread
- On startup and every 30 min: for each active schedule, downloads embeddings
  and stores them in the per-schedule Redis HNSW index

#### `core/schedule_face_matcher.py` (NEW)
- `ScheduleFaceMatcher` class — thin wrapper
- `search_face_in_schedule(embedding, schedule_id)` → calls ScheduleIndicesManager
- Returns `{student_id, name, distance}` or None

#### `core/camera_worker.py` (REWRITTEN)
- Old: searched global `idx:faces` index (all students)
- New: resolves active schedule per camera each frame via `RoomScheduleMapper`
- Resets `marked_students` and `recog_counter` when schedule changes mid-session
- Shows "No Class" label when no active schedule (no attendance marked)
- Calls `matcher.search_face_in_schedule(emb, schedule_id)`
- Passes explicit `schedule_id` to `AttendancePoster.post_attendance()`

#### `core/poster.py` (CHANGED)
- Old: `post_attendance(student_id)` — hardcoded `schedule_id=0` in offline queue
- New: `post_attendance(student_id, schedule_id)` — real schedule_id stored in
  SQLite pending queue and sent in every POST

#### `ui/main_window.py` (CHANGED)
- Old: used `EmbeddingSync` (global sync)
- New: uses `ScheduleSync` → `RoomScheduleMapper` → `OrganizedEmbeddingSync` chain
- `CameraWorker` now receives `mapper` as a dependency
- `closeEvent()` stops both `OrganizedEmbeddingSync` and `ScheduleSync` cleanly

#### `config.py` (CHANGED)
- Added `SCHEDULE_SYNC_INTERVAL = 1800` (30 min resync)
- Added `FETCH_EXTRA_SESSIONS = true`
- Added `SYNC_TIME_WITH_CLOUD = true`
- `CAMERAS` dict now includes `room_id` per camera entry

---

## Startup Sequence

```
1. ModelHub.load()              → InsightFace + YOLO ready
2. ScheduleSync.start()         → fetch today's schedules from cloud
3. RoomScheduleMapper.build()   → map cameras to schedules
4. OrganizedEmbeddingSync.start() → download per-schedule embeddings to Redis
5. CameraWorker × N             → one thread per camera, schedule-aware
6. AttendancePoster             → background HTTP + SQLite offline queue
```

---

## What the Edge Sends to Cloud

```json
POST /api/attendance
{
  "student_id": "TEE01",
  "schedule_id": 1,
  "status": "present"
}
```

The cloud uses `schedule_id` directly — no guessing from time.

---

## Offline Behaviour

| Situation | Behaviour |
|---|---|
| Cloud unreachable at startup | Uses SQLite schedule cache from last sync |
| Cloud down mid-session | Attendance saved to `pending_attendance.db` |
| Cloud comes back | Retry loop sends all pending records automatically |
| Schedule changes | Edge re-syncs on next 30 min interval |