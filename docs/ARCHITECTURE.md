# Architecture Overview

## System Components

### 1. Face Recognition Module (`backend/services/face_recognition/`)

- **insightface_handler.py** - InsightFace model initialization and management
- **face_encoder.py** - Extract face embeddings from images
- **face_matcher.py** - Compare face embeddings and find matches

**Flow**: Image → Face Detection → Feature Extraction → Embedding Vector

### 2. Cache Layer (`backend/services/cache/`)

- **redis_handler.py** - Redis connection management
- **embedding_cache.py** - Store/retrieve face embeddings
- **cache_utils.py** - Cache utilities and helpers

**Purpose**: Fast similarity search of face embeddings

### 3. Database Layer (`backend/services/database/`)

- **user_service.py** - User/Student CRUD operations
- **attendance_service.py** - Attendance recording and retrieval
- **schedule_service.py** - Class schedule management

**Purpose**: Persistent storage of user data and attendance records

### 4. Camera Service (`backend/services/camera/`)

- **camera_controller.py** - Connect and control IP cameras
- **frame_processor.py** - Process video frames
- **stream_handler.py** - Handle continuous video streams

**Purpose**: Real-time face recognition from camera feeds

### 5. Authentication Service (`backend/services/auth/`)

- **jwt_handler.py** - JWT token generation and validation
- **password_utils.py** - Password hashing and verification

**Purpose**: Secure API access and user authentication

### 6. API Routes (`backend/routes/`)

- **auth.py** - Authentication endpoints
- **student.py** - Student management
- **classroom.py** - Classroom management
- **schedule.py** - Schedule endpoints
- **recognition.py** - Face recognition endpoints
- **attendance.py** - Attendance endpoints
- **camera.py** - Camera control endpoints
- **dashboard.py** - Dashboard data endpoints

### 7. Data Models (`backend/models/`)

- **user.py** - User/Student model
- **classroom.py** - Classroom model
- **attendance.py** - Attendance record model
- **schedule.py** - Class schedule model
- **face_embedding.py** - Face embedding metadata

## Data Flow

### Registration Flow

```
Student Registration Form
    ↓
Capture Face Image
    ↓
InsightFace (Extract Features)
    ↓
Generate Embedding Vector
    ↓
Store in Redis (for fast search)
    ↓
Store metadata in PostgreSQL
```

### Recognition Flow

```
IP Camera / Video Input
    ↓
Capture Frame
    ↓
InsightFace (Extract Features)
    ↓
Generate Embedding Vector
    ↓
Query Redis (Similarity Search)
    ↓
Find Matching Student
    ↓
Record Attendance in PostgreSQL
```

### Attendance Dashboard Flow

```
Lecturer Login
    ↓
Query PostgreSQL for Attendance Records
    ↓
Filter by Class & Date
    ↓
Display on Web Interface
```

## Deployment Architecture

```
┌─────────────────────────────────────────────────┐
│                    Client (Browser)             │
└────────────────────────┬────────────────────────┘
                         │
┌────────────────────────▼────────────────────────┐
│            Frontend Server (Nginx)              │
│          (HTML/CSS/JS files)                   │
└────────────────────────┬────────────────────────┘
                         │
┌────────────────────────▼────────────────────────┐
│         Flask API Server (Docker)               │
│  ├─ Authentication                             │
│  ├─ Face Recognition                           │
│  ├─ Attendance Management                      │
│  └─ Camera Control                             │
└───┬─────────────────┬──────────────────┬───────┘
    │                 │                  │
┌───▼──┐    ┌────────▼────────┐  ┌──────▼───┐
│Redis │    │   PostgreSQL    │  │IP Camera │
│(Cache)    │  (User Data)    │  │(Streams) │
└──────┘    └─────────────────┘  └──────────┘
```

## Scalability Considerations

1. **Horizontal Scaling**: Multiple Flask instances behind load balancer
2. **Caching**: Redis reduces database queries
3. **Async Tasks**: Celery for background face encoding jobs
4. **Database Optimization**: Indexes on frequently queried columns
5. **Camera Integration**: Queue system for handling multiple camera feeds
