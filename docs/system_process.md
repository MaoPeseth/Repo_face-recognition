# FaceTrack — Complete System Process Description

> Face Recognition Attendance System  
> Institution: [Your University Name]  
> Academic Year: 2025–2026

---

## Table of Contents

1. [System Architecture Overview](#1-system-architecture-overview)
2. [Technology Stack](#2-technology-stack)
3. [Phase 1 — Admin Setup (Cloud Dashboard)](#3-phase-1--admin-setup-cloud-dashboard)
4. [Phase 2 — Student Registration](#4-phase-2--student-registration)
5. [Phase 3 — Edge Application Startup](#5-phase-3--edge-application-startup)
6. [Phase 4 — Real-Time Attendance Recognition](#6-phase-4--real-time-attendance-recognition)
7. [Phase 5 — Attendance Posted to Cloud](#7-phase-5--attendance-posted-to-cloud)
8. [Phase 6 — Web Dashboard and Analytics](#8-phase-6--web-dashboard-and-analytics)
9. [Data Storage Summary](#9-data-storage-summary)
10. [Cloud Infrastructure](#10-cloud-infrastructure)
11. [API Endpoints Reference](#11-api-endpoints-reference)
12. [Security and Anti-Spoofing](#12-security-and-anti-spoofing)

---

## 1. System Architecture Overview

The system is composed of **three independent applications** that work together over HTTP and Redis:

```
┌───────────────────────────────────┐
│       Registration App            │
│  Local PC · Python · Browser Cam  │
│  Enrolls students + face vectors  │
└───────────────────┬───────────────┘
                    │ POST /api/students
                    │ POST /api/capture_face
                    │ POST /api/finalize_registration
                    ▼
┌───────────────────────────────────────────────────────┐
│             Cloud Web Application                     │
│  GCP VM · https://facetrack-teed.duckdns.org         │
│  34.21.215.158 · Port 443/80 (Nginx → Flask)         │
│                                                       │
│  Flask + 7 Blueprints  ◄──── Lecturers / Admin login  │
│  PostgreSQL            ─── Student info, schedules,   │
│  Redis (RediSearch)         attendance records        │
│  Docker + Nginx             Face embeddings (HNSW)   │
└───────────────────────┬───────────────────────────────┘
                        │ GET  /api/schedules/today
                        │ GET  /api/embeddings/for-schedule/{id}
                        │ POST /api/attendance
                        │ GET  /api/server-time
                        ▼
┌───────────────────────────────────────────────────────┐
│          Edge Desktop Application                     │
│  Classroom PC · Python · PyQt6                        │
│                                                       │
│  InsightFace (buffalo_sc) ── Detects and embeds faces │
│  YOLO (best.pt)           ── Anti-spoofing            │
│  Redis (local)            ── Per-schedule face index  │
│  4 IP Cameras (RTSP)      ── Live video streams       │
└───────────────────────────────────────────────────────┘
```

### Data Flow Summary

| Direction | What moves |
|---|---|
| Registration App → Cloud | Student profile + 75 face samples → 512-dim averaged embedding |
| Cloud → Edge | Today's schedules + per-class face embeddings (every 30 min) |
| Edge → Cloud | Confirmed attendance records (student ID, schedule ID, timestamp, status) |
| Browser → Cloud | Admin CRUD operations (rooms, subjects, schedules, lecturers) |
| Cloud → Browser | Attendance tables, analytics charts, live detection feed |

---

## 2. Technology Stack

### Cloud Backend
| Component | Technology | Purpose |
|---|---|---|
| Web Framework | Flask 2.3 + Gunicorn | REST API server |
| ORM | Flask-SQLAlchemy + Alembic | PostgreSQL access and migrations |
| Authentication | Flask-JWT-Extended + bcrypt | JWT tokens, password hashing |
| Database | PostgreSQL | All relational data |
| Cache / Vector Search | Redis + RediSearch (HNSW) | Face embedding similarity search |
| Task Scheduler | APScheduler | Background sync jobs |
| Excel Export | openpyxl 3.1.2 | Formatted attendance reports |
| Image Handling | Pillow | Student profile photos |
| Container | Docker + Docker Compose | Isolated, reproducible deployment |
| Reverse Proxy | Nginx | HTTP routing, SSL termination |

### Edge Desktop Application
| Component | Technology | Purpose |
|---|---|---|
| UI Framework | PyQt6 + QStackedWidget | Desktop GUI with multi-panel navigation |
| Face Detection & Embedding | InsightFace (buffalo_sc) | 512-dimensional face vectors, detection |
| Anti-Spoofing | YOLO (custom best.pt) | Detect printed photos and screen-displayed faces |
| Image Enhancement | OpenCV CLAHE | Histogram equalization for low-light conditions |
| Vector Search | Redis HNSW (local) | Per-schedule cosine similarity search |
| Camera Input | OpenCV VideoCapture + RTSP | IP camera streams |
| HTTP Client | requests | Cloud API communication |

### Frontend (Web Dashboard)
| Component | Technology | Purpose |
|---|---|---|
| Pages | HTML5 + Vanilla JS (11 pages) | Attendance management dashboard |
| Styling | CSS custom properties (`[data-theme]`) | Light / Dark theme switching |
| Charts | Chart.js | Attendance rate, late rate trend graphs |
| Data Export | Fetch API + openpyxl backend | Excel file download |

---

## 3. Phase 1 — Admin Setup (Cloud Dashboard)

Before the system can take attendance, an administrator logs into the cloud web dashboard at `http://34.21.215.158` and configures the following once:

### 3.1 Lecturer Accounts
- Navigate to **Lecturers** page → Add New Lecturer
- Fields: full name (English), email, phone, role (`Lecturer` or `Dept. Head`)
- Backend stores in PostgreSQL `users` table with bcrypt-hashed password
- Lecturer receives login credentials to access their dashboard

### 3.2 Rooms
- Navigate to **Schedule Setup** → Rooms tab
- Fields: room name (e.g., `Room 206`), RTSP camera URL (e.g., `rtsp://10.4.70.84:8554/cam`)
- The **RTSP URL** is the critical link — it connects the cloud room record to the physical camera on the Edge device
- Stored in PostgreSQL `rooms` table with `id`, `room_name`, `rtsp_url`, `is_active`

### 3.3 Subjects
- Navigate to **Classes** page → Add Subject
- Fields: subject code (e.g., `TEL401`), subject name (e.g., `Telecommunication Systems`)
- Stored in PostgreSQL `subjects` table

### 3.4 Weekly Schedules
- Navigate to **Schedule Setup** → Create Schedule
- Fields: room, subject, lecturer, year (1–4), section (A/B/C), day of week, start time (HH:MM), end time (HH:MM), semester, academic year
- This creates a `Schedule` record linking: `room_id → subject_id → lecturer_id → year/section → time slot`
- The `schedule_id` becomes the key identifier used by both the Edge and the Attendance system

```
Schedule record example:
  id          = 7
  room_id     = 1   → Room 206 (rtsp://10.4.70.84:8554/cam)
  subject_id  = 3   → TEL401 Telecommunication Systems
  year        = 4
  section     = A
  day_of_week = Monday
  start_time  = 07:00
  end_time    = 09:00
  semester    = 1
  academic_year = 2025-2026
```

### 3.5 Extra / One-Off Sessions
- Navigate to **Extra Class** page
- Books a one-time session for a specific date that falls outside the regular weekly timetable
- Stored in PostgreSQL `extra_sessions` table with `date`, `room_id`, `start_time`, `end_time`, optional `note`
- Edge device fetches these via `GET /api/schedules/today/with-extra-sessions`

---

## 4. Phase 2 — Student Registration

When a new student joins, an admin uses the **Registration App** (local Python application with browser-based face capture):

### 4.1 Student Profile Entry

The admin fills a web form with:
- Student ID (primary key, e.g., `TEE2001`)
- Name (English)
- Name (Khmer)
- Year (1–4)
- Section (A/B/C)
- Contact number

On submit: `POST /api/students`  
Backend writes a new row into PostgreSQL `STUDENTS_info` table and returns the `student_id`.

### 4.2 Browser Camera Capture (75 Samples)

The page redirects to the camera capture page, which uses the browser's `getUserMedia` API to access the webcam — no server-side camera is needed.

The interface presents **15 pose instructions** in sequence:

> "Look straight at camera", "Turn head slightly left", "Turn head slightly right",  
> "Look up", "Look down", "Tilt head left", "Tilt head right",  
> "Move closer to camera", "Move further from camera", "Smile naturally",  
> "Neutral expression", "Raise eyebrows", "Look left corner", "Look right corner", "Normal position"

For each instruction, the browser automatically captures **5 frames**, giving `15 × 5 = 75 total samples`.

Each frame is:
1. Drawn onto an HTML `<canvas>` element
2. Exported as a base64 JPEG string via `canvas.toDataURL('image/jpeg', 0.8)`
3. Sent as `POST /api/capture_face` with `{ image: "<base64>", student_id: "TEE2001" }`

### 4.3 Per-Frame Embedding Extraction (Server Side)

For each incoming frame:
1. The base64 string is decoded to bytes and opened as a PIL Image
2. Converted to a numpy RGB array
3. Passed to **InsightFace** `model_app.get(img_array)`
4. InsightFace returns detected faces with `det_score` and `embedding` (512 floats)
5. If detection confidence > threshold: embedding stored temporarily in Redis as raw bytes:
   ```
   r.lpush("embeddings:{student_id}", embedding.tobytes())
   ```

### 4.4 Finalize Registration

After all 75 captures: `POST /api/finalize_registration`

Server:
1. Retrieves all stored embedding byte strings from Redis `embeddings:{student_id}`
2. Deserializes each with `np.frombuffer(b, dtype=np.float32)` → shape `(512,)`
3. Stacks into array `(N, 512)` and computes `np.mean(embeddings, axis=0)`
4. Normalizes: `avg_emb = avg_emb / np.linalg.norm(avg_emb)` → unit vector
5. Saves to Redis HNSW global index:
   ```
   Key:    person:{student_id}
   Fields: student_id, name_en, embedding (2048 raw bytes)
   Index:  idx:faces (COSINE distance, DIM=512, HNSW)
   ```
6. Also persists to PostgreSQL `face_embeddings` table (permanent backup)
7. Sets `Student.face_registered = True`
8. Cleans up temporary Redis key `embeddings:{student_id}`

The student's biometric identity is now enrolled. Their face vector is stored as **2,048 bytes** (512 × 4-byte float32) in both Redis (for fast search) and PostgreSQL (for durability).

---

## 5. Phase 3 — Edge Application Startup

When the classroom PC launches the Edge application (`python main.py`):

### 5.1 UI Initialization

PyQt6 creates the main window with `QStackedWidget` containing:
- **Overview panel** — grid of 4 camera cards with live thumbnails and daily counters
- **Room detail panel** — full-size live feed for one camera with recognition log and stats
- **Settings panel** — camera config, threshold sliders, model status

### 5.2 Load AI Models (Background Thread)

A `ModelLoader` QThread starts immediately to avoid freezing the UI:

```
Step 1: Load InsightFace (buffalo_sc model)
  - FaceAnalysis(name="buffalo_sc", providers=["CPUExecutionProvider"])
  - app.prepare(ctx_id=0, det_size=(320, 320), det_thresh=0.65)
  
Step 2: Load YOLO (best.pt)
  - ultralytics YOLO("path/to/best.pt")
  - Detects class: "printed_photo", "screen_face"
  
Step 3: Connect to local Redis (localhost:6379)
  - Verify connection with r.ping()
```

### 5.3 Time Synchronization

Before any timestamps are recorded:
```
GET /api/server-time
→ server returns { timestamp: 1749823456.78, iso_format: "2026-06-13T07:24:16" }
→ edge calculates: time_offset = server_time - local_time
→ all subsequent attendance timestamps use: time.time() + time_offset
```

This ensures the Edge clock and Cloud clock stay in sync even if the classroom PC has clock drift.

### 5.4 Schedule Synchronization

`ScheduleSync` thread calls:
```
GET /api/schedules/today/with-extra-sessions
```

Response includes:
```json
{
  "regular_schedules": [
    {
      "schedule_id": 7,
      "room_id": 1,
      "room_name": "Room 206",
      "subject_code": "TEL401",
      "year": 4,
      "section": "A",
      "day_of_week": "Monday",
      "start_time": "07:00:00",
      "end_time": "09:00:00",
      "student_ids": ["TEE2001", "TEE2002", "TEE2003", ...]
    }
  ],
  "extra_sessions": [...],
  "timestamp": 1749823456.78
}
```

This sync repeats every **30 minutes** (`SCHEDULE_SYNC_INTERVAL = 1800`) in the background.

### 5.5 Face Embedding Synchronization

`OrganizedEmbeddingSync` iterates over every schedule returned in Step 5.4:

For each `schedule_id`:
```
GET /api/embeddings/for-schedule/{schedule_id}
```

Response:
```json
{
  "schedule_id": 7,
  "embeddings": [
    {
      "key": "TEE2001",
      "student_id": "TEE2001",
      "name": "Piseth Mao",
      "embedding": "<base64-encoded 2048 bytes>"
    },
    ...
  ],
  "embedding_count": 43
}
```

For each embedding received:
1. Base64 decode → bytes → `np.frombuffer(bytes, dtype=np.float32)` → shape `(512,)`
2. Store in local Redis:
   ```
   Key:   schedule:{schedule_id}:person:{student_id}
   Fields: student_id, name, embedding (raw bytes)
   ```
3. Create or update Redis HNSW index for this schedule:
   ```
   Index: idx:faces:schedule:{schedule_id}
   Type:  HNSW, COSINE distance, DIM=512
   ```

**Why per-schedule indices?**  
Face search is limited to only the ~45 students enrolled in the active class, not the entire database of hundreds of students. This dramatically improves both speed and accuracy — fewer candidates means fewer false matches.

### 5.6 Room → Schedule Mapping

`RoomScheduleMapper` builds an in-memory map:
```python
{
  "CAM_ROOM_206": {
    "room_id": 1,
    "schedule_id": 7,       # whichever schedule is active NOW
    "subject": "TEL401",
    "year": 4,
    "section": "A",
    "start_time": "07:00",
    "end_time": "09:00"
  },
  "CAM_ROOM_207": { ... },
  ...
}
```

This map is checked on every frame to determine which schedule is currently running in each room.

### 5.7 Camera Threads Start

One `CameraWorker` QThread is created per camera (4 total):

| Camera Key | Camera ID | Room | room_id | Source |
|---|---|---|---|---|
| CAM_ROOM_001 | 0 | Room 001 | 2 | Local webcam (id=0) |
| CAM_ROOM_206 | 1 | Room 206 | 1 | rtsp://10.4.70.84:8554/cam |
| CAM_ROOM_207 | 2 | Room 207 | 3 | rtsp://192.168.1.102:554/stream |
| CAM_ROOM_612NET | 3 | Room 612net | 4 | rtsp://192.168.1.103:554/stream |

Each thread connects via `cv2.VideoCapture(source)` and enters the main recognition loop.

---

## 6. Phase 4 — Real-Time Attendance Recognition

This is the core of the system. The recognition loop runs on every camera frame, simultaneously across all 4 camera threads.

### 6.1 Frame Processing Pipeline

```
┌─────────────────────────────────────────────────────┐
│ CAMERA FRAME (BGR image from RTSP/webcam)           │
└───────────────────────────┬─────────────────────────┘
                            │
              ┌─────────────▼─────────────┐
              │  CLAHE Enhancement         │
              │  Convert BGR→GREY          │
              │  Apply histogram equalize  │
              │  Convert GREY→BGR          │
              │  (improves low-light detection)│
              └─────────────┬─────────────┘
                            │
          ┌─────────────────▼─────────────────────┐
          │  YOLO Anti-Spoofing (every 3rd frame)  │
          │  Detect: printed_photo, screen_face    │
          │  Filter: object area > 40% of frame    │
          │  Cache result for next 2 frames        │
          └─────────────────┬─────────────────────┘
                            │
              ┌─────────────▼─────────────┐
              │  InsightFace Detection     │
              │  Detect all faces in frame │
              │  Extract 512-dim embedding │
              │  per detected face         │
              └─────────────┬─────────────┘
                            │
                    ┌───────▼───────┐
                    │ For each face │
                    └───────┬───────┘
                            │
         ┌──────────────────▼──────────────────────┐
         │ CHECK 1: det_score < 0.65?               │
         │ → YES: Skip face (low confidence)        │
         └──────────────────┬──────────────────────┘
                            │ NO
         ┌──────────────────▼──────────────────────┐
         │ CHECK 2: Overlap YOLO spoof box > 30%?  │
         │ → YES: Blur region + draw RED box        │
         │         label "CHEAT DETECTED"           │
         └──────────────────┬──────────────────────┘
                            │ NO
         ┌──────────────────▼──────────────────────┐
         │ CHECK 3: Active schedule for this camera?│
         │ → NO: Draw GREY box + "No Class"        │
         └──────────────────┬──────────────────────┘
                            │ YES
         ┌──────────────────▼──────────────────────┐
         │ REDIS SEARCH:                            │
         │ Search idx:faces:schedule:{schedule_id} │
         │ Using cosine distance (HNSW)             │
         │ Threshold: distance > 0.40?              │
         │ → UNKNOWN: Draw CYAN box + "Unknown"    │
         └──────────────────┬──────────────────────┘
                            │ MATCH FOUND
         ┌──────────────────▼──────────────────────┐
         │ CHECK 4: Student already marked or       │
         │          in 10-min cooldown?             │
         │ → YES: Draw GREY box + "{name} ✓"       │
         └──────────────────┬──────────────────────┘
                            │ NO
         ┌──────────────────▼──────────────────────┐
         │ INCREMENT recog_counter[student_id]      │
         │                                          │
         │ counter < 100?                           │
         │ → Draw GREEN box                         │
         │   Label "Verifying N/100"                │
         │                                          │
         │ counter == 100?                          │
         │ → POST attendance to cloud               │
         │ → Add to marked_students set             │
         │ → Emit attendance_marked signal to UI    │
         └─────────────────────────────────────────┘
```

### 6.2 Recognition Counter Logic

The system requires **100 consecutive matching frames** (`REQUIRED_FRAMES = 100`) before marking attendance. This prevents:
- Accidental marks from someone briefly walking past the camera
- False positives from partial face matches
- Spoofing attempts that are detected by YOLO partway through

If the face disappears or no longer matches for even one frame, the counter resets to zero and the student must be verified again.

### 6.3 On-Screen Visualization

Each face in the frame gets a bounding box with colour indicating its current state:

| Colour | Meaning |
|---|---|
| **GREEN** | Recognized student, verification in progress (shows "N/100") |
| **GREY** | Already marked this session, or no class currently scheduled |
| **CYAN** | Face detected but not recognized (Unknown person) |
| **RED** | Anti-spoofing triggered — printed photo or screen display detected |
| **BLUE** | Fully verified, attendance confirmed |

---

## 7. Phase 5 — Attendance Posted to Cloud

When a student's face has been confirmed for 100 consecutive frames:

### 7.1 Edge Posts Attendance

`AttendancePoster` (background thread) sends:
```http
POST /api/attendance
Content-Type: application/json

{
  "student_id":  "TEE2001",
  "schedule_id": 7,
  "confidence":  0.95,
  "distance":    0.21
}
```

### 7.2 Cloud Determines Status

The Flask `edge_mark_attendance()` handler:

1. Looks up the `Schedule` record for `schedule_id = 7`
2. Gets `start_time = 07:00`
3. Calculates cutoff: `07:00 + 15 minutes grace = 07:15`
4. Compares to `datetime.now()`:
   - `now <= 07:15` → status = **"present"**
   - `now > 07:15`  → status = **"late"**
5. Checks if this student already has an Attendance record for this schedule today:
   - If yes → returns `{ already_marked: true }` (no duplicate)
   - If no  → creates new `Attendance` row:
     ```
     student_id    = "TEE2001"
     schedule_id   = 7
     status        = "present"
     check_in_time = 2026-06-13 07:08:33
     ```

### 7.3 Edge Updates UI

The response `{ success: true, status: "present", student_id: "TEE2001", name: "Piseth Mao" }` triggers:
- Recognition Log panel: new row added (name, status badge, timestamp, confidence %)
- Today's Stats card: `Present +1` or `Late +1` counter increments
- Flash notification bar: "Piseth Mao — Present ✓" displayed for 4 seconds
- Overview grid card for this camera: "N today" count increments

The student is added to `marked_students` (a Python set) — they will not be processed again for the duration of this camera session, even if they remain in frame.

---

## 8. Phase 6 — Web Dashboard and Analytics

Lecturers log in at `https://facetrack-teed.duckdns.org` with their credentials. JWT tokens are issued on successful login and stored in browser `localStorage`.

### 8.1 Dashboard (`dashboard.html`)

The landing page shows:
- **Live feed panel** — last 20 check-ins with student photo, name, status badge, room, and timestamp. Auto-refreshes every 10 seconds via `GET /api/attendance/live`
- **Today's summary cards** — total check-ins, present count, late count, current date
- **System status panel** — Flask API, PostgreSQL, Redis, Face Model (green/red status indicators)

### 8.2 Attendance Page (`attendance.html`)

- Filter by date, year (1–4), section (A/B/C)
- Table columns: Student ID, Photo, Name (EN/KH), Check-in Time, Status, Room, Subject
- Status badges: green (Present), yellow (Late), red (Absent), cyan (Permission)
- **Edit status** — lecturer can manually override any status (Present / Late / Absent / Permission)
- **Delete record** — remove erroneous entries
- **Export Excel** button → `GET /api/attendance/export?date_start=…&date_end=…&year=…&section=…`

#### Excel Export Format (`openpyxl`)

The downloaded `.xlsx` file contains:

**Sheet 1: "Attendance"**
- Row 1: Title "FACETRACK — ATTENDANCE REPORT" (navy `#1E3A5F`, white bold text, height 34px)
- Row 2: Filter summary ("Date: … | Year 4 | Section A | Records: 43")
- Row 3: Spacer
- Row 4: Column headers (blue `#2E5FA3`, white bold)
- Rows 5+: Data rows, colour-coded by status:
  - Present → green background `#D4EDDA`, green text `#155724`
  - Late → yellow background `#FFF3CD`, yellow-brown text `#856404`
  - Absent → red background `#F8D7DA`, dark red text `#721C24`
  - Permission → cyan background `#D1ECF1`, teal text `#0C5460`
- Freeze panes at row 5 (headers always visible when scrolling)
- Columns: Student ID (14), Name EN (22), Name KH (22), Year (8), Section (10), Subject (22), Room (15), Check-in Time (22), Status (13)

**Sheet 2: "Legend"**
- Header row (navy) + 4 coloured rows explaining each status colour

### 8.3 Analytics Page (`analytics.html`)

Provides per-student attendance analysis over a date range:

`GET /api/attendance/analytics?year=4&section=A&date_start=…&date_end=…`

For each student:
- **Present count** — arrived on time
- **Late count** — arrived after grace period
- **Absent count** — sessions with no record (virtual absence) + explicit absences
- **Permission count** — approved absences
- **Attendance rate** — `(present + late) / total_sessions × 100%`
- **Late rate** — `late / (present + late) × 100%`
- **Consecutive absences** — counted backwards from most recent session

**Warning flags** (automated):
| Level | Conditions |
|---|---|
| `critical` | attendance_rate < 70% OR absent ≥ 6 OR consecutive_absent ≥ 3 |
| `warning` | attendance_rate < 80% OR absent ≥ 3 OR late_rate > 30% |
| `ok` | All thresholds passed |

Students sorted: critical → warning → ok, then worst attendance rate first.

### 8.4 Other Dashboard Pages

| Page | API Used | Purpose |
|---|---|---|
| **Students** (`students.html`) | `GET /api/students` | Student directory, photo gallery, face registration status |
| **Lecturers** (`lecturers.html`) | `GET /api/lecturers` | User management |
| **Classes** (`classes.html`) | `GET /api/subjects`, `GET /api/schedules` | Subject and schedule overview |
| **Schedule Setup** (`admin-schedule.html`) | Full scheduling CRUD | Rooms, subjects, weekly timetable |
| **Extra Class** (`extra-class.html`) | `POST /api/extra-sessions` | One-off session booking |
| **Monitor** (`monitor.html`) | `GET /api/rooms/{id}/latest_detection` | Live detection events, polls every 3s |
| **Search Students** (`search-students.html`) | `GET /api/students/{id}` | Student profile with attendance history |

---

## 9. Data Storage Summary

### PostgreSQL Tables

| Table | Key Fields | Stores |
|---|---|---|
| `users` | id, email, password_hash, role | Lecturer/Admin accounts |
| `students` | student_id (PK), name_en, name_kh, year, section, picture, face_registered | Student profiles |
| `rooms` | id, room_name, rtsp_url, is_active | Physical classrooms |
| `subjects` | id, subject_code, subject_name | Course catalogue |
| `schedules` | id, room_id, subject_id, lecturer_id, year, section, day_of_week, start_time, end_time, semester, academic_year | Weekly timetable |
| `extra_sessions` | id, date, room_id, subject_id, year, section, start_time, end_time, note | One-off classes |
| `attendance` | id, student_id, schedule_id, status, check_in_time | Attendance records |
| `face_embeddings` | id, student_id, key_suffix, embedding (bytes), variant | Permanent face vector backup |

### Redis (Cloud — Global Index)

| Key Pattern | Purpose |
|---|---|
| `person:{student_id}` | Hash: student_id, name_en, embedding (raw bytes) |
| `idx:faces` | HNSW index over all `person:*` keys, COSINE distance, DIM=512 |
| `embeddings:{student_id}` | Temporary list during registration (cleared on finalize) |

### Redis (Edge — Per-Schedule Indices)

| Key Pattern | Purpose |
|---|---|
| `schedule:{id}:person:{student_id}` | Hash: student_id, name, embedding for one class |
| `idx:faces:schedule:{id}` | HNSW index covering only students enrolled in schedule {id} |

### Edge RAM (Non-Persistent)

| Variable | Type | Purpose |
|---|---|---|
| `marked_students` | `set[str]` | Student IDs marked this session (reset on app restart) |
| `recog_counter` | `dict[str, int]` | Consecutive frame counter per student |
| `cooldown_tracker` | `dict[str, datetime]` | Last mark time per student |
| `yolo_cache` | `dict` | Cached YOLO result for frames N-1 and N-2 |
| `schedule_map` | `dict` | camera_key → active schedule info |

---

## 10. Cloud Infrastructure

### GCP VM Layout

```
GCP VM (34.21.215.158, e2-standard-2)
│
├── Nginx (port 80)
│       location / → proxy_pass http://127.0.0.1:5000
│       (future: port 443 with Let's Encrypt SSL)
│
├── Docker: facetrack_api (Flask + Gunicorn)
│       Container port: 5000
│       Env: DATABASE_URL, REDIS_URL, JWT_SECRET, EDGE_API_KEY
│       Mount: ./Face_recognition/Back end → /app
│       Mount: ./uploads → /app/uploads
│
├── Docker: facetrack_postgres
│       Image: postgres:15
│       Port:  5432 (internal only)
│       Volume: postgres_data (persistent)
│
└── Docker: facetrack_redis
        Image: redis/redis-stack:latest
        Port:  6379 (internal only)
        Module: RediSearch (for HNSW vector index)
        Volume: redis_data (persistent)
```

### Deployment Workflow

To deploy a code change:

```bash
# On local machine
cd "Face_recognition"
git add .
git commit -m "description of change"
git push origin main

cd ..   # back to parent repo
git add Face_recognition
git commit -m "Update submodule pointer"
git push origin master

# SSH into GCP VM
ssh user@34.21.215.158

cd /path/to/website
git pull origin master
git submodule update --init --recursive

# Rebuild container (--no-cache required for file changes)
docker compose build --no-cache
docker compose up -d

# Verify
docker compose ps
docker compose logs facetrack_api --tail=30
```

### Docker Compose Services

```yaml
services:
  facetrack_api:
    build: ./Face_recognition/Back end
    ports: ["5000:5000"]
    depends_on: [postgres, redis]
    
  postgres:
    image: postgres:15
    volumes: [postgres_data:/var/lib/postgresql/data]
    
  redis:
    image: redis/redis-stack:latest
    volumes: [redis_data:/data]
```

---

## 11. API Endpoints Reference

### Authentication
| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Login → returns JWT token |
| POST | `/api/auth/logout` | Invalidate session |

### Students
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/students` | List all students (filterable by year/section) |
| POST | `/api/students` | Register new student |
| GET | `/api/students/{id}` | Get student profile |
| PATCH | `/api/students/{id}` | Update student info |
| DELETE | `/api/students/{id}` | Remove student |
| GET | `/api/students/{id}/photo` | Stream profile photo |

### Embeddings (Face Vectors)
| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/embeddings/register` | Save normalized face embedding |
| PUT | `/api/embeddings/{id}` | Replace all embeddings for a student |
| GET | `/api/embeddings/all` | Dump all embeddings (edge sync) |
| GET | `/api/embeddings/for-schedule/{id}` | Per-class embedding subset (edge sync) |
| GET | `/api/embeddings/status` | Count registered embeddings |

### Scheduling
| Method | Endpoint | Purpose |
|---|---|---|
| GET/POST | `/api/rooms` | List / create rooms |
| PATCH/DELETE | `/api/rooms/{id}` | Update / delete room |
| GET/POST | `/api/subjects` | List / create subjects |
| PATCH/DELETE | `/api/subjects/{id}` | Update / delete subject |
| GET/POST | `/api/schedules` | List all / create schedule |
| PATCH/DELETE | `/api/schedules/{id}` | Update / delete schedule |
| GET | `/api/schedules/active` | Schedules active right now |
| GET | `/api/schedules/today` | Today's schedules + enrolled students |
| GET | `/api/schedules/today/with-extra-sessions` | Today's schedules + extra sessions |
| GET/POST/DELETE | `/api/extra-sessions` | Extra one-off sessions |
| GET | `/api/server-time` | Server timestamp for edge clock sync |

### Attendance
| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/attendance` | Edge marks attendance (student_id known) |
| POST | `/api/attendance/recognize` | Edge sends embedding; cloud searches + marks |
| POST | `/api/attendance/mark` | Manual mark by admin |
| GET | `/api/attendance` | List records by date + year/section |
| PATCH | `/api/attendance/{id}` | Override status |
| DELETE | `/api/attendance/{id}` | Remove record |
| GET | `/api/attendance/live` | Last N check-ins (dashboard feed) |
| GET | `/api/attendance/today/summary` | Today's totals for stat cards |
| GET | `/api/attendance/analytics` | Per-student analytics over date range |
| GET | `/api/attendance/export` | Download formatted Excel file |

### Live Detection
| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/rooms/{id}/detection` | Edge reports a recognition event |
| GET | `/api/rooms/{id}/latest_detection` | Browser polls for recent events |

---

## 12. Security and Anti-Spoofing

### 12.1 YOLO Anti-Spoofing System

The Edge application runs a custom-trained YOLO model (`best.pt`) specifically designed to distinguish **real human faces** from **fake face presentations**:

**Detection targets:**
- `printed_photo` — A photograph of a student's face printed on paper or held up to the camera
- `screen_face` — A photo or video of a student's face displayed on a phone or laptop screen

**Processing pipeline (every 3rd frame):**
1. YOLO runs inference on the full camera frame
2. Any detected object with confidence ≥ 0.30 is flagged
3. Objects covering more than **40% of the frame area** are filtered out (likely a genuine close-up face, not a small held-up photo)
4. Remaining detections are marked as spoof regions
5. For each subsequent frame (including the 2 frames where YOLO didn't run), the cached spoof region is checked
6. Any face bounding box that overlaps with the spoof region by more than **30%** (IoU) is rejected

**Visual feedback:**
- Spoof region: blurred pixel block drawn over the fake face
- Bounding box: RED, labelled "CHEAT DETECTED"
- The student is NOT added to the recognition counter

### 12.2 Multi-Frame Confirmation

Even after passing all spoof checks, the system requires **100 consecutive frames** where the same student's face matches with distance ≤ 0.40 (cosine similarity ≥ 0.60). This means:
- A single-frame flash of a photo cannot trigger attendance
- Impersonation attempts are rejected because they cannot sustain a match across 100 frames
- At typical 30fps, 100 frames ≈ 3.3 seconds of continuous, verified face presence

### 12.3 Cooldown Prevention

After a student is marked, they are added to:
1. `marked_students` set — blocks re-marking for the entire camera session
2. `cooldown_tracker` dict — blocks re-marking for **10 minutes** even if the app restarts

### 12.4 Duplicate Prevention (Cloud)

The cloud API checks for existing Attendance records before inserting:
```python
Attendance.query.filter(
    Attendance.student_id  == student_id,
    Attendance.schedule_id == schedule_id,
    db.func.date(Attendance.check_in_time) == today,
).first()
```
If a record already exists, the API returns `already_marked: true` without creating a duplicate.

### 12.5 Web Authentication

- All web routes require JWT token (stored in browser `localStorage`)
- Passwords hashed with bcrypt (salt rounds = 12)
- Roles: `Lecturer` (read + own data), `Dept. Head` / `Admin` (full access)
- API key (`X-API-Key` header) required for the edge embedding sync endpoints

---

## Appendix: Key Configuration Values

All Edge parameters are defined in `Edge_desk_move/Edge_desk/config.py` and can be overridden via environment variables:

| Parameter | Default | Description |
|---|---|---|
| `FLASK_BASE_URL` | `https://facetrack-teed.duckdns.org` | Cloud API base URL |
| `INSIGHTFACE_MODEL` | `buffalo_sc` | InsightFace model name |
| `DET_SIZE` | `(320, 320)` | Face detection input resolution |
| `DET_THRESH` | `0.65` | Minimum detection confidence |
| `SIMILARITY_THRESHOLD` | `0.40` | Maximum cosine distance for a valid match |
| `REQUIRED_FRAMES` | `100` | Consecutive frames before marking |
| `COOLDOWN_MINUTES` | `10` | Re-mark cooldown period |
| `YOLO_ENABLED` | `true` | Enable anti-spoofing |
| `YOLO_CONF` | `0.30` | YOLO minimum confidence threshold |
| `YOLO_EVERY_N` | `3` | Run YOLO every N frames (performance) |
| `SCHEDULE_SYNC_INTERVAL` | `1800` | Schedule re-sync interval (seconds) |
| `LATE_GRACE_MINUTES` | `15` | (Cloud) Minutes after start before "Late" status |

---

*Document generated: 2026-06-13*  
*System status: Deployed — https://facetrack-teed.duckdns.org (GCP VM 34.21.215.158)*
