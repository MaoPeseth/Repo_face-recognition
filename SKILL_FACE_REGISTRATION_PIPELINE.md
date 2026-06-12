---
name: "Face Registration Pipeline"
description: "Multi-step workflow for registering student faces offline and syncing to Flask cloud backend"
scope: "workspace"
domain: "face-recognition-system"
created: "2026-05-26"
---

# Face Registration Pipeline Skill

## Overview

This skill documents the **end-to-end face registration workflow** for the Face Recognition system:

- **Client** (Registration_App): Captures student face data offline
- **Background Sync**: Uploads to cloud when internet available
- **Backend** (Flask): Stores student records and embeddings

The system is **offline-first** — registration works without internet; changes sync automatically when connected.

---

## High-Level Flow

```mermaid
graph LR
    A["Registration_App<br/>(Desktop GUI)"] -->|Capture face<br/>+ student data| B["Local SQLite DB<br/>(pending_students)"]
    B -->|Background thread<br/>checks every 60s| C["CloudUploader"]
    C -->|POST /api/students| D["Flask Backend<br/>(PostgreSQL)"]
    C -->|POST /api/embeddings/register| E["Flask Backend<br/>(Redis HNSW)"]
    D --> F["Student Record<br/>+ Photo"]
    E --> G["Face Embedding<br/>Vector Index"]
```

---

## Workflow Steps

### Phase 1: Local Registration (Registration_App)

#### Step 1.1: Start Application

**File**: `Registration_App/register_app.py`

```bash
python register_app.py
```

Actions:

- Initialize PyQt6 GUI
- Create/verify local SQLite database at `Registration_App/registration.db`
- Load InsightFace model (buffalo_sc) — CPU only
- Start CloudUploader background thread

**Decision Point**: Is internet available?

- ✅ Yes → CloudUploader syncs immediately
- ❌ No → App works offline, syncs when reconnected

#### Step 1.2: Student Registration Form

**File**: `Registration_App/ui/register_tab.py`

User inputs:

- `student_id` (required): Unique identifier
- `name_en` (required): English name
- `name_kh` (optional): Khmer name
- `year` (optional): Academic year
- `section` (optional): Class/section
- `contact` (optional): Phone/email

#### Step 1.3: Face Capture (15 Poses)

**File**: `Registration_App/core/face_capture.py`

Capture sequence (config in `Registration_App/config.py`):

1. Normal face: 5 poses (straight, left, right, up, down)
2. With glasses: 5 poses (same angles)
3. With mask: 5 poses (same angles)

Per pose:

- Capture 5 frames at 800ms intervals (config: `FRAME_INTERVAL_MS`, `SAMPLES_PER_STEP`)
- Use InsightFace (buffalo_sc model) to detect face
- Extract 512-dim embedding per frame
- Average embeddings across frames → final embedding per pose

**Quality Checks**:

- Detection confidence ≥ 0.65 (config: `FACE_DET_SCORE`)
- Clear face required (score > threshold)
- Fails gracefully with user-friendly error messages

#### Step 1.4: Photo Capture & Storage

**File**: `Registration_App/ui/register_tab.py`

- Capture single high-quality photo from first pose
- Save to `Registration_App/photos/{student_id}.jpg`
- File stored in local filesystem

#### Step 1.5: Save to Local Database

**File**: `Registration_App/core/local_db.py`

Action: `save_student()`

Saves to `pending_students` table:

| Column                       | Type    | Details                    |
| ---------------------------- | ------- | -------------------------- |
| `id`                         | INTEGER | Auto-increment ID          |
| `student_id`                 | TEXT    | Unique constraint          |
| `name_en`, `name_kh`         | TEXT    | Names                      |
| `year`, `section`, `contact` | Various | Optional metadata          |
| `photo_path`                 | TEXT    | Relative path in `photos/` |
| `embedding`                  | BLOB    | 512-float vector (bytes)   |
| `synced`                     | INTEGER | 0 = pending, 1 = synced    |
| `sync_error`                 | TEXT    | Error message if failed    |

**State**: Record marked as `synced = 0` (pending)

---

### Phase 2: Background Cloud Sync

#### Step 2.1: CloudUploader Thread Start

**File**: `Registration_App/core/uploader.py` → `CloudUploader.start()`

Actions:

- Spawn daemon thread named "CloudUploader"
- Run `_loop()` which:
  - Sleep `SYNC_INTERVAL` seconds (config: 60s)
  - Check if pending records exist
  - Trigger `_do_sync()` if found

**Configuration** (in `Registration_App/config.py`):

```python
CLOUD_URL     = "http://localhost:5000"  # Flask backend URL
CLOUD_TIMEOUT = 10                        # seconds per request
SYNC_INTERVAL = 60                        # seconds between attempts
```

#### Step 2.2: Fetch Unsynced Records

**File**: `Registration_App/core/local_db.py` → `get_unsynced()`

Query:

```sql
SELECT id, student_id, name_en, name_kh, year, section, contact, photo_path, embedding
FROM pending_students
WHERE synced = 0
ORDER BY created_at ASC
```

Returns list of tuples (one per pending student).

#### Step 2.3: Check Cloud Connectivity

**File**: `Registration_App/core/uploader.py` → `check_cloud()`

Action: `GET {CLOUD_URL}/health`

- Timeout: 3 seconds
- If unreachable → retry on next loop (60s later)
- If reachable → proceed to upload

#### Step 2.4: Upload Student Record & Photo

**File**: `Registration_App/core/uploader.py` → `_upload_student()`

**Endpoint**: `POST {CLOUD_URL}/api/students`

**Payload** (multipart/form-data):

```
student_id: "STU-001"
name_en:    "John Doe"
name_kh:    "សម្ដេច"
year:       2024
section:    "A1"
contact:    "855-12345678"
picture:    <binary file content>
```

**Backend Processing** ([routes/students.py](Face_recognition/Back%20end/routes/students.py#L92)):

- Validate student_id uniqueness
- Store in PostgreSQL `students` table:
  - `student_id` (PK)
  - `name_en`, `name_kh`
  - `year`, `section`, `contact`
  - `picture` (LargeBinary — BLOB)
  - `picture_mime` (e.g., "image/jpeg")
  - `created_at` (timestamp)

**HTTP Response**:

```json
{
  "success": true,
  "student_id": "STU-001",
  "message": "Student created"
}
```

#### Step 2.5: Upload Face Embedding

**File**: `Registration_App/core/uploader.py` → `_upload_embedding()`

**Endpoint**: `POST {CLOUD_URL}/api/embeddings/register`

**Payload** (JSON):

```json
{
  "student_id": "STU-001",
  "name_en": "John Doe",
  "embedding": [0.123, -0.456, ..., 0.789]  // 512 floats
}
```

**Backend Processing** ([routes/embedding.py](Face_recognition/Back%20end/routes/embedding.py#L11)):

1. Validate embedding is exactly 512 floats
2. L2-normalize: `emb = emb / ||emb||`
3. Store in **Redis HNSW index** for fast similarity search:
   - `person:{student_id}:normal` → embedding
   - `person:{student_id}:glasses` → embedding (if captured)
   - `person:{student_id}:mask` → embedding (if captured)
4. Return `{ success: true, student_id, message }`

**HTTP Response** (200 OK):

```json
{
  "success": true,
  "student_id": "STU-001",
  "message": "Embedding registered"
}
```

#### Step 2.6: Mark as Synced

**File**: `Registration_App/core/local_db.py` → `mark_synced()`

Action: Update local DB

```sql
UPDATE pending_students
SET synced = 1, synced_at = CURRENT_TIMESTAMP
WHERE id = <record_id>
```

**State**: Record now marked as `synced = 1` (complete)

#### Step 2.7: Handle Errors

**File**: `Registration_App/core/uploader.py` → `_do_sync()`

**Error Cases**:

| Error                        | Action                           | Code                           |
| ---------------------------- | -------------------------------- | ------------------------------ |
| **Connection timeout**       | Skip rest of batch, retry in 60s | `ConnectionError`              |
| **HTTP 400 (validation)**    | Record error, retry next batch   | `mark_error()`                 |
| **HTTP 500 (server)**        | Record error, retry next batch   | `mark_error()`                 |
| **Embedding already exists** | Manual intervention needed       | Check `/api/embeddings/update` |

**Error Logging**:

```sql
UPDATE pending_students
SET sync_error = "<error message>"
WHERE id = <record_id>
```

Records can be inspected via UI or SQL to diagnose issues.

---

### Phase 3: Completion & Verification

#### Step 3.1: Verify Sync Success

**File**: Registration_App UI → "Pending" tab

Users see:

- ✅ **Synced**: Green checkmark + timestamp
- ⚠️ **Error**: Red error message (click to see details)
- ⏳ **Pending**: Yellow status (waiting to sync)

#### Step 3.2: Verify Backend Storage

**File**: Flask backend

Check PostgreSQL:

```bash
SELECT student_id, name_en, picture_mime FROM students WHERE student_id = 'STU-001';
```

Check Redis HNSW:

```bash
redis-cli
> KEYS person:STU-001:*
person:STU-001:normal
person:STU-001:glasses
person:STU-001:mask
```

---

## Configuration Reference

### Registration_App

**File**: `Registration_App/config.py`

```python
# Cloud connection
CLOUD_URL     = "http://localhost:5000"  # Flask backend
CLOUD_TIMEOUT = 10                        # seconds

# Camera
CAMERA_INDEX  = 0                         # USB camera 0
CAMERA_WIDTH  = 1280
CAMERA_HEIGHT = 720
CAMERA_FPS    = 30

# Face capture
SAMPLES_PER_STEP  = 5                     # frames per pose
FRAME_INTERVAL_MS = 800                   # ms between frames
FACE_DET_SIZE = (320, 320)                # detection input size
FACE_CTX_ID   = -1                        # -1 = CPU
FACE_DET_SCORE = 0.65                     # min detection confidence

# Storage
DB_PATH    = "registration.db"            # local SQLite
PHOTOS_DIR = "photos/"                    # photo storage

# Sync
SYNC_INTERVAL = 60                        # seconds between auto-sync
```

### Flask Backend

**File**: `Face_recognition/Back end/config.py`

```python
SQLALCHEMY_DATABASE_URI = "postgresql://user:pass@localhost/facetrack"
REDIS_URL = "redis://localhost:6379"
```

---

## Workflow Decision Tree

```
START
  ↓
[User launches Registration_App]
  ↓
[User fills student form] → [User captures 15 poses]
  ↓
[Faces processed → 512-dim embeddings] → [Photo saved to disk]
  ↓
[Data saved to LOCAL SQLite] → synced = 0
  ↓
[CloudUploader thread running?]
  ├─ No → Register manually later
  └─ Yes → Check every 60 seconds
       ↓
       [Internet available?]
       ├─ No → Retry in 60 seconds
       └─ Yes → POST /api/students
             ↓
             [Success?]
             ├─ No → mark_error() → Retry next loop
             └─ Yes → POST /api/embeddings/register
                   ↓
                   [Success?]
                   ├─ No → mark_error() → Retry next loop
                   └─ Yes → mark_synced() → synced = 1 ✓
```

---

## Offline-First Behavior

| Scenario                        | Behavior                                                        |
| ------------------------------- | --------------------------------------------------------------- |
| **No internet at registration** | App works normally, data saved locally                          |
| **Internet available later**    | Background thread detects + syncs automatically                 |
| **Sync fails (timeout/500)**    | Retries every 60 seconds, no data loss                          |
| **Sync partially succeeds**     | Embedding uploaded but student fails? Error recorded, can retry |
| **Cloud down indefinitely**     | App continues working; syncs queued locally until cloud returns |

**User-Facing**: Registration experience is seamless — no sync UI blocking. Background thread handles it.

---

## Common Tasks

### Manual Sync

```python
from Registration_App.core.uploader import CloudUploader

uploader = CloudUploader()
result = uploader.sync_now()  # Sync immediately
print(result)  # { synced: N, failed: N, errors: [...] }
```

### Query Pending Students (Local)

```bash
sqlite3 Registration_App/registration.db
SELECT student_id, name_en, synced, sync_error FROM pending_students;
```

### Query Synced Students (Cloud)

```bash
curl http://localhost:5000/api/students
```

### Resync a Failed Record

```sql
UPDATE pending_students SET synced = 0, sync_error = NULL WHERE student_id = 'STU-001';
-- App will retry on next sync loop
```

### Delete a Student Fully

1. **From PostgreSQL**: `DELETE FROM students WHERE student_id = '...'`
2. **From Redis**: `DEL person:{student_id}:*`
3. **From local SQLite**: `DELETE FROM pending_students WHERE student_id = '...'`

---

## Troubleshooting

### Issue: "Face detection failed"

- Check lighting (well-lit environment)
- Face must be clear (front-facing or angled)
- Increase `FACE_DET_SCORE` threshold if needed (lower = more sensitive)

### Issue: "Cloud unreachable"

- Verify `CLOUD_URL` in config
- Check Flask backend is running: `curl http://localhost:5000/health`
- Check network connectivity

### Issue: "Embedding already exists"

- Student was already registered to the cloud
- Use `PATCH /api/embeddings/update` to replace, or delete and re-register

### Issue: Sync stuck at pending

- Check error in UI or `sync_error` column
- Manually trigger: `uploader.sync_now()`
- Check Flask logs for detailed error

---

## Files Involved

| Path                                                | Purpose                    |
| --------------------------------------------------- | -------------------------- |
| `Registration_App/register_app.py`                  | Entry point                |
| `Registration_App/core/face_capture.py`             | InsightFace wrapper        |
| `Registration_App/core/local_db.py`                 | Local SQLite operations    |
| `Registration_App/core/uploader.py`                 | Cloud sync thread          |
| `Registration_App/ui/register_tab.py`               | Registration form UI       |
| `Face_recognition/Back end/routes/students.py`      | Student CRUD endpoint      |
| `Face_recognition/Back end/routes/embedding.py`     | Embedding storage endpoint |
| `Face_recognition/Back end/postgreSQL/models.py`    | Student ORM model          |
| `Face_recognition/Back end/redis_cache/redis_db.py` | Redis embedding index      |

---

## When to Use This Skill

✅ **Use this skill when**:

- Debugging student registration failures (local or cloud)
- Adding new fields to student registration
- Modifying face capture pipeline (poses, embedding quality)
- Integrating with external systems (e.g., pre-populate from CSV)
- Troubleshooting sync issues
- Understanding offline-first architecture

❌ **Don't use when**:

- Debugging face recognition accuracy (use attendance/detection pipeline)
- Modifying schedule or attendance tracking
- Troubleshooting camera streaming (use Edge_desk/)

---

## Suggested Follow-Up Skills

1. **Face Recognition Detection Pipeline**: How edge devices detect faces in real-time
2. **Attendance Marking Workflow**: How detected faces are matched to registered students
3. **Redis HNSW Indexing**: Deep dive into embedding similarity search
4. **PostgreSQL Student Management**: Managing student records (CRUD, bulk operations)
