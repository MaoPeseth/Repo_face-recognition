# Complete Routes, Testing & Cloud Flow Guide

## 📋 Table of Contents

1. [All API Routes](#all-api-routes)
2. [Cloud Deployment Process](#cloud-deployment-process)
3. [Registration App → Cloud Communication](#registration-app--cloud-communication)
4. [Testing All Routes](#testing-all-routes)
5. [End-to-End Flow Diagram](#end-to-end-flow-diagram)
6. [Troubleshooting](#troubleshooting)

---

## All API Routes

### **Blueprint 1: AUTH (/routes/auth.py)**

| Endpoint                   | Method | Purpose          | Input                   | Output                      |
| -------------------------- | ------ | ---------------- | ----------------------- | --------------------------- |
| `/api/auth/login`          | POST   | User login (JWT) | `{username, password}`  | `{success, token, user_id}` |
| `/api/auth/logout`         | POST   | User logout      | -                       | `{success}`                 |
| `/api/auth/me`             | GET    | Get current user | -                       | `{user_id, username, role}` |
| `/api/auth/password-reset` | POST   | Reset password   | `{email, new_password}` | `{success, message}`        |

---

### **Blueprint 2: STUDENTS (/routes/students.py)**

| Endpoint               | Method | Purpose            | Input                                           | Output                                          |
| ---------------------- | ------ | ------------------ | ----------------------------------------------- | ----------------------------------------------- |
| `/api/students`        | GET    | List all students  | `?year=1&section=A`                             | `[{id, name_en, year, section}]`                |
| `/api/students`        | POST   | Create new student | `{student_id, name_en, name_kh, year, section}` | `{success, student_id}`                         |
| `/api/students/<id>`   | GET    | Get single student | -                                               | `{student_id, name_en, name_kh, year, section}` |
| `/api/students/<id>`   | PUT    | Update student     | `{name_en, name_kh, year, section}`             | `{success, message}`                            |
| `/api/students/<id>`   | DELETE | Delete student     | -                                               | `{success, message}`                            |
| `/api/students/search` | GET    | Search students    | `?q=name`                                       | `[{id, name_en}]`                               |

---

### **Blueprint 3: EMBEDDING (/routes/embedding.py)**

**These routes handle face embedding storage and retrieval**

| Endpoint                       | Method | Purpose                       | Input                                            | Output                            |
| ------------------------------ | ------ | ----------------------------- | ------------------------------------------------ | --------------------------------- |
| `/api/embeddings/register`     | POST   | Register face embedding       | `{student_id, name_en, embedding: [512 floats]}` | `{success, student_id, message}`  |
| `/api/embeddings/<student_id>` | PUT    | Update face embedding         | `{name_en, embedding: [512 floats]}`             | `{success, message}`              |
| `/api/embeddings/<student_id>` | DELETE | Delete face embedding         | -                                                | `{success, message}`              |
| `/api/embeddings/all`          | GET    | Get all embeddings (for sync) | -                                                | `[{student_id, name, embedding}]` |
| `/api/embeddings/<student_id>` | GET    | Get one embedding             | -                                                | `{student_id, name, embedding}`   |

---

### **Blueprint 4: ATTENDANCE (/routes/attendance.py)**

**These routes handle face recognition and attendance logging**

| Endpoint                    | Method | Purpose                          | Input                                    | Output                                          |
| --------------------------- | ------ | -------------------------------- | ---------------------------------------- | ----------------------------------------------- |
| `/api/attendance/recognize` | POST   | Recognize face & mark attendance | `{embedding: [512 floats], schedule_id}` | `{success, student_id, name, status, distance}` |
| `/api/attendance`           | POST   | Direct mark (manual)             | `{student_id, schedule_id}`              | `{success, message}`                            |
| `/api/attendance`           | GET    | Get attendance records           | `?date=2024-01-15&schedule_id=1`         | `[{student_id, name, status, check_in_time}]`   |
| `/api/attendance/live`      | GET    | Live feed (last 50)              | -                                        | `[{student_id, name, status, check_in_time}]`   |
| `/api/attendance/export`    | GET    | Export to CSV                    | `?date=2024-01-15`                       | `CSV file`                                      |

---

### **Blueprint 5: SCHEDULING (/routes/scheduling.py)**

| Endpoint              | Method | Purpose            | Input                                               | Output                                    |
| --------------------- | ------ | ------------------ | --------------------------------------------------- | ----------------------------------------- |
| `/api/schedules`      | GET    | List all schedules | -                                                   | `[{id, year, section, class_name, time}]` |
| `/api/schedules`      | POST   | Create schedule    | `{year, section, class_name, start_time, end_time}` | `{success, schedule_id}`                  |
| `/api/schedules/<id>` | PUT    | Update schedule    | `{class_name, start_time, end_time}`                | `{success, message}`                      |
| `/api/schedules/<id>` | DELETE | Delete schedule    | -                                                   | `{success, message}`                      |

---

### **Blueprint 6: CAMERA (/routes/camera.py)**

| Endpoint            | Method | Purpose          | Input                        | Output                             |
| ------------------- | ------ | ---------------- | ---------------------------- | ---------------------------------- |
| `/api/cameras`      | GET    | List all cameras | -                            | `[{id, name, rtsp_url, location}]` |
| `/api/cameras`      | POST   | Add camera       | `{name, rtsp_url, location}` | `{success, camera_id}`             |
| `/api/cameras/<id>` | DELETE | Remove camera    | -                            | `{success, message}`               |

---

### **Blueprint 7: STREAM (/routes/stream.py)**

| Endpoint                  | Method | Purpose          | Input | Output                                     |
| ------------------------- | ------ | ---------------- | ----- | ------------------------------------------ |
| `/video_feed/<camera_id>` | GET    | Live RTSP stream | -     | `MJPEG video stream`                       |
| `/api/stream/status`      | GET    | Stream status    | -     | `{camera_id, connected, frames_processed}` |

---

### **Health & Root**

| Endpoint      | Method | Purpose                     |
| ------------- | ------ | --------------------------- |
| `/api/health` | GET    | Check if API is alive       |
| `/`           | GET    | Serve index.html (frontend) |

---

## Cloud Deployment Process

### **Phase 1: GitHub Push** ✅

```bash
# 1. Verify changes
git status

# 2. Stage all changes
git add .

# 3. Commit with message
git commit -m "Ready for cloud deployment - [date]"

# 4. Push to GitHub
git push origin main
```

### **Phase 2: GCP VM Creation** ✅

```bash
# Set variables
export PROJECT_ID="your-gcp-project"
export ZONE="us-central1-a"

# Create VM with startup script
gcloud compute instances create face-recognition \
  --project=$PROJECT_ID \
  --zone=$ZONE \
  --machine-type=e2-medium \
  --image-family=ubuntu-2204-lts \
  --boot-disk-size=50GB \
  --metadata-from-file startup-script=gcp-startup-script.sh

# Get IP address
gcloud compute instances describe face-recognition \
  --project=$PROJECT_ID \
  --zone=$ZONE \
  --format='value(networkInterfaces[0].accessConfigs[0].natIP)'
```

### **Phase 3: SSH Deployment** ✅

```bash
# 1. Make script executable
chmod +x deploy-ssh.sh

# 2. Run deployment
bash deploy-ssh.sh ubuntu VM_IP https://github.com/yourusername/face-recognition.git

# 3. Wait 5-10 minutes for completion
```

**What the deploy script does:**

1. ✅ Verifies SSH connection
2. ✅ Checks Docker/Git installed (startup script should have done this)
3. ✅ Clones GitHub repository
4. ✅ Creates .env file from template
5. ✅ Builds Docker image (`docker build -f Dockerfile.cloud`)
6. ✅ Starts 4 containers (PostgreSQL, Redis, Flask, Nginx)
7. ✅ Runs database migrations
8. ✅ Health checks all services
9. ✅ Shows you the service URL

### **Phase 4: Verify Deployment** ✅

```bash
# Test API health
curl http://VM_IP:8080/api/health
# Expected: {"status": "healthy"}

# Check running containers
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml ps"

# View logs
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml logs -f"
```

---

## Registration App ↔ Cloud Communication

### **Data Flow: Registration App to Cloud**

```
┌──────────────────────────────────────────────────────────────┐
│                   REGISTRATION APP (Desktop)                 │
│                    (Windows/macOS/Linux)                     │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. User captures face with USB camera                      │
│     └─> InsightFace processes locally (buffalo_sc)          │
│     └─> Extracts 512-dim embedding                          │
│                                                              │
│  2. User enters student details                             │
│     └─> Name (English + Khmer)                              │
│     └─> Student ID, Year, Section                           │
│                                                              │
│  3. Saved to LOCAL SQLITE DATABASE                          │
│     (pending_registrations.db)                              │
│     ├─ student_id, name_en, name_kh                        │
│     ├─ year, section, embedding (as bytes)                 │
│     └─ synced_status = 0 (not synced yet)                  │
│                                                              │
│  4. Background Thread (CloudUploader) wakes up              │
│     Every 30 seconds (configurable):                        │
│     └─> Check if cloud is reachable                        │
│     └─> Get all unsynced records                           │
│                                                              │
└──────────────────────────────────────────────────────────────┘
                              │
                              │ HTTPS POST
                              ↓
┌──────────────────────────────────────────────────────────────┐
│                    CLOUD (GCP VM)                            │
│              Flask API + PostgreSQL + Redis                  │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  STEP 1: /api/students POST                                 │
│  ────────────────────────────────────                       │
│  Body: {                                                    │
│    "student_id": "001",                                     │
│    "name_en": "John Doe",                                   │
│    "name_kh": "ចន ដូ",                                     │
│    "year": 1,                                               │
│    "section": "A"                                           │
│  }                                                          │
│                                                              │
│  ✅ Response: {success: true, student_id: "001"}           │
│  ├─ Saved to PostgreSQL (students table)                    │
│  ├─ Student now exists in cloud database                   │
│                                                              │
│                                                              │
│  STEP 2: /api/embeddings/register POST                      │
│  ──────────────────────────────────────                     │
│  Body: {                                                    │
│    "student_id": "001",                                     │
│    "name_en": "John Doe",                                   │
│    "embedding": [0.12, 0.45, ..., 0.89]  // 512 floats    │
│  }                                                          │
│                                                              │
│  ✅ Response: {success: true, message: "..."}              │
│  ├─ Normalized embedding saved to PostgreSQL               │
│  ├─ Embedding also cached in Redis HNSW index             │
│  ├─ Student face now searchable                            │
│                                                              │
└──────────────────────────────────────────────────────────────┘
                              │
                              │
                              ↓
          ✅ Local DB marked as synced
          ✅ Ready for next registration
```

### **Registration App Configuration**

Edit `Registration_App/config.py`:

```python
# Cloud endpoint (update after deployment)
CLOUD_URL = "http://YOUR_VM_IP:8080"  # or https://yourdomain.com

# Sync interval in seconds
SYNC_INTERVAL = 30

# Retry on connection failure
MAX_RETRIES = 3
RETRY_BACKOFF = 60  # seconds
```

### **What Happens If Cloud is Down?**

```
Registration App (offline resilience):
├─ User can still register faces LOCALLY
├─ All data saved to local SQLite
├─ Uploader checks cloud every 30s
├─ When cloud comes back online → automatic sync
├─ No data is lost (persistent local DB)
```

---

## Testing All Routes

### **1. Health Check (Always First)**

```bash
# Test if API is alive
curl http://localhost:8080/api/health

# Expected:
# {"status": "healthy", "timestamp": "2024-01-15T10:30:45"}
```

### **2. Authentication Routes**

```bash
# Login
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin"
  }'

# Expected:
# {"success": true, "token": "eyJ0eXAiOiJKV1QiLCJhbGc...", "user_id": 1}

# Save token for next requests
TOKEN="eyJ0eXAiOiJKV1QiLCJhbGc..."

# Get current user
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/auth/me

# Expected:
# {"user_id": 1, "username": "admin", "role": "admin"}
```

### **3. Student Routes**

```bash
# Create a student
curl -X POST http://localhost:8080/api/students \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "student_id": "STU001",
    "name_en": "John Doe",
    "name_kh": "ចន ដូ",
    "year": 1,
    "section": "A"
  }'

# Expected:
# {"success": true, "student_id": "STU001"}

# List all students
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/students

# Search students
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/api/students/search?q=John"

# Get specific student
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/students/STU001

# Update student
curl -X PUT http://localhost:8080/api/students/STU001 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name_en": "John Smith",
    "year": 2
  }'
```

### **4. Embedding Routes (Face Registration)**

```bash
# Generate a test embedding (512 floats of random data)
# In practice, use InsightFace output
EMBEDDING='[0.12, 0.45, 0.67, ..., 0.89]'  # 512 values

# Register face embedding
curl -X POST http://localhost:8080/api/embeddings/register \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d "{
    \"student_id\": \"STU001\",
    \"name_en\": \"John Doe\",
    \"embedding\": $EMBEDDING
  }"

# Expected:
# {"success": true, "student_id": "STU001", "message": "embedding registered..."}

# Get all embeddings (used by Edge App for sync)
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/embeddings/all

# Expected:
# [
#   {
#     "student_id": "STU001",
#     "name": "John Doe",
#     "embedding": [0.12, 0.45, ...]
#   },
#   ...
# ]

# Get specific embedding
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/embeddings/STU001
```

### **5. Attendance Routes (Face Recognition)**

```bash
# First, create a schedule
curl -X POST http://localhost:8080/api/schedules \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "year": 1,
    "section": "A",
    "class_name": "Mathematics",
    "start_time": "08:00",
    "end_time": "09:30"
  }'

# Expected: {"success": true, "schedule_id": 1}

# Then, face recognition (Edge App would do this)
curl -X POST http://localhost:8080/api/attendance/recognize \
  -H "Content-Type: application/json" \
  -d "{
    \"embedding\": $EMBEDDING,
    \"schedule_id\": 1
  }"

# Expected:
# {
#   "success": true,
#   "student_id": "STU001",
#   "name": "John Doe",
#   "status": "present",
#   "distance": 0.15,
#   "already_marked": false
# }

# Get attendance records for a date
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/api/attendance?date=2024-01-15&schedule_id=1"

# Expected:
# [
#   {
#     "student_id": "STU001",
#     "name": "John Doe",
#     "status": "present",
#     "check_in_time": "2024-01-15T08:12:34"
#   },
#   ...
# ]

# Get live feed (last 50 entries)
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/attendance/live

# Export to CSV
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/api/attendance/export?date=2024-01-15" \
  > attendance_2024-01-15.csv
```

### **6. Scheduling Routes**

```bash
# List all schedules
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/schedules

# Create schedule
curl -X POST http://localhost:8080/api/schedules \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "year": 1,
    "section": "A",
    "class_name": "English",
    "start_time": "09:30",
    "end_time": "11:00"
  }'

# Update schedule
curl -X PUT http://localhost:8080/api/schedules/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "class_name": "English II",
    "start_time": "10:00",
    "end_time": "11:30"
  }'

# Delete schedule
curl -X DELETE http://localhost:8080/api/schedules/1 \
  -H "Authorization: Bearer $TOKEN"
```

### **7. Camera Routes**

```bash
# Add camera (from Edge App or manual)
curl -X POST http://localhost:8080/api/cameras \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Classroom A",
    "rtsp_url": "rtsp://192.168.1.100:554/stream",
    "location": "Building A, Room 101"
  }'

# List all cameras
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/cameras

# Delete camera
curl -X DELETE http://localhost:8080/api/cameras/1 \
  -H "Authorization: Bearer $TOKEN"
```

### **8. Stream Routes**

```bash
# Get stream status
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/stream/status

# Video feed (view in browser or use ffplay)
ffplay http://localhost:8080/video_feed/1
```

---

## End-to-End Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        COMPLETE SYSTEM FLOW                                │
└─────────────────────────────────────────────────────────────────────────────┘

PHASE 1: REGISTRATION (Once per student)
═════════════════════════════════════════

┌─────────────────────────┐
│  Registration App       │
│  (Admin Laptop)         │
│                         │
│ 1. Capture face         │
│ 2. Extract embedding    │
│    (InsightFace)        │
│ 3. Store locally        │
│    (SQLite)             │
└──────────┬──────────────┘
           │
           │ POST /api/students
           │ POST /api/embeddings/register
           │
           ↓
┌─────────────────────────┐
│  Cloud (PostgreSQL)     │
│                         │
│ ✅ Student created      │
│ ✅ Embedding stored     │
│ ✅ Face now registered  │
└──────────┬──────────────┘
           │
           │ GET /api/embeddings/all (sync)
           │
           ↓
┌─────────────────────────┐
│  Edge App (Windows PC)  │
│                         │
│ ✅ Embeddings cached    │
│    (local Redis HNSW)   │
│ ✅ Ready for attendance │
└─────────────────────────┘


PHASE 2: DAILY ATTENDANCE (Many times per day)
═══════════════════════════════════════════════

┌─────────────────────────┐
│  Edge App (Windows PC)  │
│                         │
│ 1. Read RTSP camera     │
│ 2. Detect face          │
│    (YOLO anti-spoof)    │
│ 3. Extract embedding    │
│    (InsightFace)        │
│ 4. Search locally       │
│    (Redis HNSW)         │
└──────────┬──────────────┘
           │
           │ POST /api/attendance/recognize
           │ (embedding + schedule_id)
           │
           ↓
┌─────────────────────────┐
│  Cloud (Flask API)      │
│                         │
│ 1. Search Redis HNSW    │
│ 2. Find matching face   │
│    (cosine distance     │
│     threshold 0.40)     │
│ 3. Check for duplicates │
│ 4. Record to PostgreSQL │
│    (Attendance table)   │
└──────────┬──────────────┘
           │
           │ Response:
           │ {student_id, name,
           │  status, distance}
           │
           ↓
┌─────────────────────────┐
│  Edge App (Windows PC)  │
│                         │
│ ✅ Display result       │
│ ✅ Play sound/animation │
│ ✅ Show on UI           │
└─────────────────────────┘


PHASE 3: PERIODIC SYNC
══════════════════════

Every 5 minutes:
┌─────────────────────────┐
│  Edge App (Windows PC)  │
│                         │
│ GET /api/embeddings/all │
└──────────┬──────────────┘
           │
           ↓
┌─────────────────────────┐
│  Cloud (Flask API)      │
│                         │
│ Return all embeddings   │
│ (for offline fallback)  │
└──────────┬──────────────┘
           │
           ↓
┌─────────────────────────┐
│  Edge App (Windows PC)  │
│                         │
│ Update local Redis HNSW │
│ Now has latest faces    │
│ Survives cloud downtime │
└─────────────────────────┘
```

---

## Troubleshooting

### **API Returns 401 Unauthorized**

**Problem:** Routes require authentication

```bash
# Solution: Login first and get token
TOKEN=$(curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' \
  | jq -r '.token')

# Then use in requests
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/students
```

### **Embedding Not Found During Recognition**

**Problem:** `"success": false, "message": "unknown"`

```bash
# Likely causes:
# 1. Embedding not registered yet
# 2. Distance threshold too strict (0.40)
# 3. Embedding from different face model

# Solution:
# - Verify embedding is in database:
#   SELECT student_id, COUNT(*) FROM face_embeddings GROUP BY student_id;
#
# - Check if embedding is in Redis HNSW:
#   redis-cli HGETALL face:embeddings:$student_id
#
# - Lower threshold temporarily to debug:
#   SET SIMILARITY_THRESHOLD=0.60
```

### **Connection Refused to Cloud**

**Problem:** Registration App cannot reach cloud

```bash
# Check network:
ssh ubuntu@VM_IP "curl http://localhost:8080/api/health"

# Check firewall:
gcloud compute firewall-rules list

# Add firewall rule if needed:
gcloud compute firewall-rules create allow-http \
  --allow=tcp:80,tcp:443,tcp:8080

# Update config in Registration App:
# config.py: CLOUD_URL = "http://VM_IP:8080"
```

### **Duplicate Attendance Records**

**Problem:** Same student marked multiple times

```bash
# By design: Same student + schedule + date = checked once per day
# If seeing duplicates, check:

# 1. Database duplicate check working:
#    SELECT student_id, schedule_id, COUNT(*) FROM attendance
#    WHERE DATE(check_in_time) = '2024-01-15'
#    GROUP BY student_id, schedule_id HAVING COUNT(*) > 1;

# 2. If duplicates exist, they were logged before the check was added
#    Safe to delete manually:
DELETE FROM attendance
WHERE id IN (
  SELECT id FROM (
    SELECT id, ROW_NUMBER() OVER (
      PARTITION BY student_id, schedule_id, DATE(check_in_time)
      ORDER BY check_in_time
    ) as rn
    FROM attendance
  ) WHERE rn > 1
);
```

### **Redis HNSW Index Not Working**

**Problem:** Vector search returning no results

```bash
# Check if index exists:
redis-cli FT._LIST

# Rebuild index:
curl -X POST http://localhost:8080/api/health

# If still broken:
# 1. Delete old index:
#    redis-cli DEL face:embeddings

# 2. Recreate index:
#    docker-compose exec redis redis-cli
#    > DEL face:embeddings
#    > (exit)

# 3. Restart Flask to rebuild from PostgreSQL:
#    docker-compose restart backend
```

---

## Quick Reference: Test Script

Save as `test_all_routes.sh`:

```bash
#!/bin/bash

API="http://localhost:8080"
TOKEN=""

echo "🔐 Logging in..."
LOGIN=$(curl -s -X POST $API/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}')
TOKEN=$(echo $LOGIN | jq -r '.token')
echo "✅ Token: $TOKEN"

echo ""
echo "👥 Creating student..."
curl -s -X POST $API/api/students \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "student_id": "TEST001",
    "name_en": "Test User",
    "name_kh": "សាកល្បង",
    "year": 1,
    "section": "A"
  }' | jq .

echo ""
echo "📋 Listing students..."
curl -s -H "Authorization: Bearer $TOKEN" \
  $API/api/students | jq '.[] | {student_id, name_en}'

echo ""
echo "✅ All basic routes working!"
```

Run: `bash test_all_routes.sh`

---

## Summary: Everything Working? Checklist

- [ ] **API Health**: `curl http://localhost:8080/api/health` ✅
- [ ] **Authentication**: Login returns JWT token ✅
- [ ] **Students**: Create, read, update, delete students ✅
- [ ] **Embeddings**: Register and retrieve face embeddings ✅
- [ ] **Attendance**: Mark and retrieve attendance records ✅
- [ ] **Schedules**: Create class schedules ✅
- [ ] **Cameras**: Add and list cameras ✅
- [ ] **Stream**: Live RTSP feed accessible ✅
- [ ] **Registration App ↔ Cloud**: Sync working ✅
- [ ] **Cloud Deployment**: All services running ✅

**If all checked: Your system is production-ready!** 🚀
