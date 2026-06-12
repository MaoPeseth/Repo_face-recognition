"""
╔══════════════════════════════════════════════════════════════════════════════╗
║           FACETRACK — EDGE DESKTOP APPLICATION                              ║
║           Royal University of Phnom Penh (RUPP)                             ║
║           Department of Electrical & Electronics Engineering (TEED)          ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM OVERVIEW
═══════════════
FaceTrack is a hybrid edge-cloud face recognition attendance system.
It consists of two main components that work together:

  1. EDGE SERVER (this application — Edge_desk/)
     Runs on an on-site Windows PC at the school.
     Physically connected to IP cameras via ethernet LAN.
     Does all heavy AI processing locally.
     Never streams raw video to the cloud.

  2. CLOUD SERVER (Back end/ — deployed on Hetzner CX23, Singapore)
     Flask REST API + PostgreSQL + Redis.
     Stores all permanent data.
     Serves the web dashboard to lecturers and department head.
     Receives only small JSON results from the edge (≈200 bytes per event).

──────────────────────────────────────────────────────────────────────────────
EDGE APPLICATION — WHAT IT DOES
──────────────────────────────────────────────────────────────────────────────

STEP 1 — Sync embeddings from cloud on startup
  core/sync_embeddings.py
  → GET /api/embeddings/all from Flask cloud
  → Downloads all student face embeddings (512-dim float32 vectors)
  → Writes them to local Redis HNSW index
  → Repeats every 5 minutes to pick up newly registered students
  → If cloud is unreachable, uses existing local Redis cache

STEP 2 — Read RTSP camera streams
  core/stream_reader.py
  → One background thread per camera
  → Reads from IP cameras via RTSP over LAN ethernet
  → Always keeps latest frame available (no buffering lag)
  → Auto-reconnects if stream drops

STEP 3 — Anti-spoofing detection (YOLO26n)
  core/processor.py — model file: yolo26n.pt
  → Runs YOLO26n on every frame
  → Detects photo attacks and screen-based spoofing
  → Blurs any detected spoof regions with Gaussian + median blur
  → Spoofed regions are invisible to InsightFace (cannot be recognised)

STEP 4 — Face recognition (InsightFace buffalo_sc)
  core/processor.py
  → InsightFace detects faces in the (already blurred) frame
  → Extracts a 512-dimensional L2-normalised face embedding per face
  → Skips any face that overlaps a blurred spoof region

STEP 5 — Local Redis HNSW vector search
  core/processor.py
  → Compares incoming embedding against all stored student embeddings
  → Uses cosine distance (threshold: 0.40 from SIMILARITY_THRESHOLD env)
  → Returns: student_id, name_en, distance, confidence (1 - distance)
  → If no match below threshold → face is "Unknown"
  → Fallback: linear scan if HNSW index not configured

STEP 6 — Cooldown check
  core/cooldown.py
  → Prevents the same student being logged multiple times per class
  → Default cooldown: 300 seconds (5 minutes) per student per camera
  → Thread-safe — works across multiple camera workers

STEP 7 — POST attendance result to cloud
  core/poster.py
  → Mode A: POST /api/attendance
            Body: { student_id, camera_id, confidence, distance, timestamp }
            Flask auto-finds the active schedule by current day + time
  → Mode B: POST /api/attendance/recognize
            Body: { embedding: [512 floats], schedule_id }
            Flask does the Redis search server-side
            Used as fallback when local Redis is unavailable
  → Saves to local SQLite first (pending_attendance.db)
  → Retries failed POSTs every 60 seconds when cloud comes back online
  → Runs in background thread — never blocks camera processing loop

STEP 8 — PyQt6 desktop display
  ui/main_window.py, ui/camera_grid.py, ui/log_panel.py, ui/header_bar.py
  → 2×2 grid of live camera feeds displayed on screen
  → Green box + name label on recognised students
  → Red box on unknown faces
  → Blurred region + warning banner on spoof attempts
  → Right panel: scrollable live recognition log (name, camera, confidence, time)
  → Header: logo, live clock, status chips (Redis / YOLO / InsightFace)
  → Status bar: FPS, cloud status, today's count

──────────────────────────────────────────────────────────────────────────────
CLOUD SERVER — WHAT IT DOES (Back end/)
──────────────────────────────────────────────────────────────────────────────

Flask REST API (7 blueprints):
  auth        → login, logout, session (Flask-Login)
  students    → CRUD for student profiles + photos (PostgreSQL)
  attendance  → mark present/late, list records, CSV export
  camera      → IP camera management
  embedding   → face registration, /api/embeddings/all sync endpoint
  scheduling  → schedules, rooms, subjects
  stream      → RTSP stream management

PostgreSQL 15 tables:
  users        → lecturer and department head accounts
  students     → student profiles, photos, face_registered flag
  schedules    → class timetable (day_of_week, start_time, end_time, year, section)
  rooms        → classroom names and locations
  subjects     → subject codes and names
  attendance   → check_in_time, student_id, schedule_id, status

Redis HNSW (master — cloud):
  → Stores all student face embeddings permanently
  → Key format: person:{student_id}
  → Fields: student_id, name, embedding (bytes)
  → This is the source of truth
  → Edge Redis is a cache synced from here

Attendance status logic:
  → LATE_GRACE_MINUTES=15 (configurable via .env)
  → If arrival <= class start + 15 min → "present"
  → If arrival >  class start + 15 min → "late"
  → Manual override statuses: "absent", "permission"

Schedule auto-detection (edge route):
  → POST /api/attendance body has no schedule_id
  → Flask matches: Schedule.day_of_week == today AND
                   Schedule.start_time <= now <= Schedule.end_time
  → Automatically finds which class is running right now

Web dashboard (Front end/):
  9 pages — login, dashboard, attendance, classes,
            student search, monitor, register, schedule, extra-class
  → Polls /api/attendance/live every 10 seconds for live feed
  → Lecturer role: view + mark attendance, register students
  → Department head role: full access including reports and CSV export

──────────────────────────────────────────────────────────────────────────────
DATA FLOW SUMMARY
──────────────────────────────────────────────────────────────────────────────

  IP Camera (LAN ethernet, RTSP)
      │
      ▼
  Edge PC (on-site, no GPU needed)
      ├── YOLO26n anti-spoofing   → blur spoof regions
      ├── InsightFace             → extract 512-dim embedding
      ├── Local Redis HNSW cache  → match student in <5ms
      ├── Cooldown check          → prevent duplicate logs
      └── POST ≈200 bytes JSON
              │
              │ HTTPS over internet
              ▼
  Hetzner CX23 (Singapore)
      ├── Flask API               → receive, validate, store
      ├── PostgreSQL              → write Attendance row
      ├── Redis HNSW master       → source of truth for embeddings
      └── Web dashboard           → lecturer/dept head views live

──────────────────────────────────────────────────────────────────────────────
INFRASTRUCTURE
──────────────────────────────────────────────────────────────────────────────

Cloud:
  Server:     Hetzner CX23 — 2 vCPU, 4 GB RAM, €4.49/month, Singapore
  OS:         Ubuntu 22.04 LTS
  Stack:      Docker (PostgreSQL 15 + Redis Stack + Flask/Gunicorn)
  Proxy:      Nginx reverse proxy on port 80/443
  SSL:        Let's Encrypt (if domain available)

Edge PC:
  OS:         Windows 10/11
  Runtime:    Python 3.10, virtual environment
  Models:     yolo26n.pt (YOLO26n nano), InsightFace buffalo_sc
  Local DB:   SQLite (pending_attendance.db) for offline fallback
  Local cache: Redis (synced from cloud on startup)

Environment variables (.env):
  LATE_GRACE_MINUTES=15          attendance grace period
  SIMILARITY_THRESHOLD=0.40      face match threshold (cosine distance)
  EDGE_API_KEY=...               shared secret for edge→cloud auth
  SECRET_KEY=...                 Flask session key
  DATABASE_URL=...               PostgreSQL connection string
  REDIS_HOST=...                 Redis host
  DEBUG=false                    production mode

──────────────────────────────────────────────────────────────────────────────
FILE STRUCTURE
──────────────────────────────────────────────────────────────────────────────

website/                         ← project root
├── Back end/                    ← Flask cloud server
│   ├── app.py                   ← Flask application factory
│   ├── config.py                ← configuration
│   ├── extensions.py            ← db, redis, login_manager instances
│   ├── decorators.py            ← role-based access decorators
│   ├── Insighface/
│   │   ├── face_model.py        ← InsightFace model loader
│   │   ├── recognize_camera.py  ← camera recognition helper
│   │   └── edge_stream.py       ← stream utilities
│   ├── postgreSQL/
│   │   ├── models.py            ← SQLAlchemy ORM models
│   │   ├── database.py
│   │   ├── db_init.py
│   │   └── config.py
│   ├── redis_cache/
│   │   ├── redis_db.py          ← HNSW index, save/search/delete embeddings
│   │   └── Register.py          ← registration helpers
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── attendance.py        ← COMPLETE ✓
│   │   ├── camera.py
│   │   ├── embedding.py         ← NEEDS: GET /api/embeddings/all added
│   │   ├── scheduling.py
│   │   ├── stream.py
│   │   └── students.py
│   ├── scheduler/
│   │   ├── __init__.py
│   │   └── daemon.py
│   └── migrations/
│
├── Front end/                   ← HTML dashboard
│   ├── index.html               ← login
│   ├── dashboard.html           ← live stats + feed
│   ├── attendance.html          ← attendance records
│   ├── classes.html
│   ├── search-students.html
│   ├── monitor.html             ← live camera view
│   ├── register.html            ← face registration
│   ├── admin-schedule.html
│   ├── extra-class.html
│   └── js/
│       ├── api.js               ← REST client
│       └── camera.js            ← getUserMedia wrapper
│
├── Edge_desk/                   ← Edge desktop app
│   ├── edge_app.py              ← main entry point
│   ├── config.py                ← CLOUD_URL, CLOUD_API_KEY, camera URLs
│   ├── core/
│   │   ├── stream_reader.py     ← RTSP threaded reader
│   │   ├── processor.py         ← NEEDS: YOLO + InsightFace pipeline
│   │   ├── camera_worker.py     ← QThread per camera
│   │   ├── poster.py            ← NEEDS: SQLite fallback + retry
│   │   ├── cooldown.py          ← duplicate prevention ✓
│   │   └── sync_embeddings.py   ← NEEDS: NEW FILE — cloud→edge sync
│   └── ui/
│       ├── main_window.py       ← main PyQt6 window
│       ├── camera_grid.py       ← 2×2 camera display
│       ├── header_bar.py        ← logo + clock + status
│       └── log_panel.py         ← recognition event log
│
├── docker-compose.yml           ← PostgreSQL + Redis + Flask
├── Dockerfile                   ← Flask container
├── requirements.txt
└── README.md

──────────────────────────────────────────────────────────────────────────────
WHAT IS COMPLETE vs WHAT NEEDS WORK
──────────────────────────────────────────────────────────────────────────────

COMPLETE ✓
  Back end/routes/attendance.py   → all routes working
  Back end/routes/auth.py         → login/logout working
  Back end/postgreSQL/models.py   → all tables defined
  Edge_desk/core/cooldown.py      → duplicate prevention working
  Edge_desk/core/stream_reader.py → RTSP reading working
  Front end/ pages                → all 9 pages built

NEEDS WORK ✗
  Back end/routes/embedding.py    → add GET /api/embeddings/all
  Edge_desk/core/processor.py     → YOLO26n + InsightFace pipeline
  Edge_desk/core/poster.py        → add SQLite fallback + retry
  Edge_desk/core/sync_embeddings.py → NEW: cloud→edge embedding sync
  Edge_desk/ui/main_window.py     → wire sync_embeddings on startup
  Front end/dashboard.html        → verify live feed polling works
  Front end/register.html         → verify embedding saved to Redis
  docker-compose.yml              → verify env vars match .env

PRIORITY ORDER TO FIX:
  1. Back end/routes/embedding.py  → add sync endpoint
  2. Edge_desk/core/sync_embeddings.py → new file
  3. Edge_desk/core/processor.py   → full pipeline
  4. Edge_desk/core/poster.py      → fallback + retry
  5. Edge_desk/ui/main_window.py   → call initialize_embeddings()
  6. Test end-to-end locally
  7. Deploy to Hetzner
"""
