# Database Implementation Guide

## Overview

Your complete database schema has been implemented with Flask-SQLAlchemy. The system supports:

- Student management
- Subject/Course management
- Attendance tracking
- Face recognition integration
- Class scheduling with overrides

## Database Schema

### Tables

#### USERS

- Stores lecturers, admins, and system users
- Fields: user_id (PK), name, role, email, password_hash, phoneNumber

#### ROOMS

- Lecture halls with IP cameras
- Fields: room_id (PK), ip_address

#### STUDENTS_info

- Student personal information
- Fields: student_id (PK), name_en, name_kh, year, contact

#### SUBJECTS

- Courses/subjects taught
- Fields: subject_id (PK), subject_name, lecturer_id (FK → USERS)

#### ENROLLMENT

- Many-to-many relationship between students and subjects
- Fields: enrollment_id (PK), student_id (FK), subject_id (FK)

#### SCHEDULE

- Regular class schedules
- Fields: schedule_id (PK), subject_id (FK), room_id (FK), day_of_week, start_time, end_time

#### ATTENDANCE

- Attendance records (from face recognition)
- Fields: attendance_id (PK), student_id (FK), subject_id (FK), room_id (FK), date, time, status

#### STUDENT_FACE_REDIS

- Face embeddings for face recognition
- Fields: id (PK), student_id (FK), face_embedding (binary)

#### SCHEDULEOVERRIDE

- Special schedule changes (room changes, rescheduled classes)
- Fields: override_id (PK), subject_id (FK), room_id (FK), date, start_time, end_time, reason

---

## Setup Instructions

### Step 1: Database Configuration

Your database config is already set up in `postgreSQL/config.py`:

```python
SQLALCHEMY_DATABASE_URI = "postgresql://postgres:Seth123@localhost:5432/flaskdb"
```

Ensure PostgreSQL is running with the correct credentials.

### Step 2: Initialize Database

Run the initialization script to create all tables:

```bash
# From the project root directory
python Back_end/init_db.py
```

This will:

1. Create all 9 tables
2. (Optional) Seed sample data for testing

Output: `✓ Database ready to use!`

### Step 3: Register API Endpoints

In your `Back_end/app.py`, add this import and registration (after the db initialization):

```python
from api_endpoints import api
app.register_blueprint(api)
```

---

## Using the System

### 1. Create a User (Lecturer/Admin)

```python
from app import app, db, User

with app.app_context():
    lecturer = User(
        name="Dr. Sokha",
        role="lecturer",
        email="sokha@university.edu",
        phoneNumber="0987654321"
    )
    lecturer.set_password("password123")  # Password gets hashed
    db.session.add(lecturer)
    db.session.commit()
```

### 2. Create Students

```python
from app import app, db, StudentsInfo

with app.app_context():
    student = StudentsInfo(
        name_en="John Doe",
        name_kh="ចន ដូ",
        year=1,
        contact="0123456789"
    )
    db.session.add(student)
    db.session.commit()
```

### 3. Create a Subject and Link to Lecturer

```python
from app import app, db, Subject

with app.app_context():
    subject = Subject(
        subject_name="Introduction to Programming",
        lecturer_id=1  # lecturer user_id
    )
    db.session.add(subject)
    db.session.commit()
```

### 4. Enroll Student in Subject

```python
from app import app, db, Enrollment

with app.app_context():
    enrollment = Enrollment(
        student_id=1,
        subject_id=1
    )
    db.session.add(enrollment)
    db.session.commit()
```

### 5. Create a Room

```python
from app import app, db, Room

with app.app_context():
    room = Room(
        room_id="A101",
        ip_address="192.168.1.10"
    )
    db.session.add(room)
    db.session.commit()
```

### 6. Create a Class Schedule

```python
from app import app, db, Schedule
from datetime import time

with app.app_context():
    schedule = Schedule(
        subject_id=1,
        room_id="A101",
        day_of_week="Monday",
        start_time=time(8, 0),
        end_time=time(10, 0)
    )
    db.session.add(schedule)
    db.session.commit()
```

### 7. Record Attendance (From Face Recognition)

```python
from app import app, db, Attendance
from datetime import date, time

with app.app_context():
    attendance = Attendance(
        student_id=1,
        subject_id=1,
        room_id="A101",
        date=date.today(),
        time=time(8, 5),
        status="present"  # 'present', 'late', 'absent'
    )
    db.session.add(attendance)
    db.session.commit()
```

### 8. Store Face Embeddings

```python
from app import app, db, StudentFaceRedis
import numpy as np

with app.app_context():
    embedding = np.random.rand(512).astype(np.float32)
    face_data = StudentFaceRedis(
        student_id=1,
        face_embedding=embedding.tobytes()  # Store as binary
    )
    db.session.add(face_data)
    db.session.commit()
```

---

## API Endpoints

### Students

- `GET /api/students` - Get all students
- `GET /api/students/<id>` - Get specific student
- `POST /api/students` - Create new student
- `PUT /api/students/<id>` - Update student
- `DELETE /api/students/<id>` - Delete student

### Subjects

- `GET /api/subjects` - Get all subjects
- `GET /api/subjects/<id>` - Get specific subject
- `POST /api/subjects` - Create new subject

### Enrollments

- `POST /api/enrollments` - Enroll student
- `GET /api/students/<id>/enrollments` - Get student's subjects
- `GET /api/subjects/<id>/students` - Get subject's students

### Attendance

- `POST /api/attendance` - Record attendance
- `GET /api/attendance/<student_id>/<subject_id>` - Get attendance for student in subject
- `GET /api/attendance/subject/<subject_id>/date/<date>` - Get attendance by date

### Schedules

- `GET /api/schedules` - Get all schedules
- `GET /api/schedules/subject/<id>` - Get schedule for subject
- `GET /api/schedules/room/<room_id>` - Get schedule for room
- `POST /api/schedules` - Create new schedule

### Rooms

- `GET /api/rooms` - Get all rooms
- `POST /api/rooms` - Create new room

### Schedule Overrides

- `POST /api/schedule-overrides` - Create override
- `GET /api/schedule-overrides/date/<date>` - Get overrides for date

### Face Data

- `POST /api/face-data/<student_id>` - Save face embedding
- `GET /api/face-data/<student_id>` - Get face embedding

### Statistics

- `GET /api/statistics/attendance-rate/<student_id>` - Calculate attendance rate

---

## Example API Requests

### Create Student

```bash
curl -X POST http://localhost:5000/api/students \
  -H "Content-Type: application/json" \
  -d '{
    "name_en": "John Doe",
    "name_kh": "ចន ដូ",
    "year": 1,
    "contact": "0123456789"
  }'
```

### Record Attendance

```bash
curl -X POST http://localhost:5000/api/attendance \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": 1,
    "subject_id": 1,
    "room_id": "A101",
    "date": "2024-04-02",
    "time": "08:05:00",
    "status": "present"
  }'
```

### Get Student Attendance Rate

```bash
curl http://localhost:5000/api/statistics/attendance-rate/1
```

---

## Integration with Face Recognition System

In your `recognize_camera.py`, when a face is recognized:

```python
import requests
from datetime import datetime, date
import time

def record_face_recognition(student_id, subject_id, room_id):
    """Send attendance to backend API"""
    payload = {
        "student_id": student_id,
        "subject_id": subject_id,
        "room_id": room_id,
        "date": date.today().isoformat(),
        "time": datetime.now().time().isoformat(),
        "status": "present"
    }

    try:
        response = requests.post(
            "http://localhost:5000/api/attendance",
            json=payload
        )
        if response.status_code == 201:
            print(f"✓ Attendance recorded for student {student_id}")
        else:
            print(f"✗ Error: {response.text}")
    except Exception as e:
        print(f"✗ Failed to record attendance: {e}")
```

---

## Useful Queries

### Get attendance for a class on a specific date

```python
from app import Attendance
from datetime import date as date_type

attendances = Attendance.query.filter_by(
    subject_id=1,
    date=date_type(2024, 4, 2)
).all()
```

### Get all students enrolled in a subject

```python
from app import Enrollment

enrollments = Enrollment.query.filter_by(subject_id=1).all()
for enrollment in enrollments:
    print(enrollment.student.name_en)
```

### Get all subjects taught by a lecturer

```python
from app import Subject

subjects = Subject.query.filter_by(lecturer_id=1).all()
```

### Calculate attendance statistics for a student

```python
from app import Attendance

records = Attendance.query.filter_by(student_id=1).all()
total = len(records)
present = len([r for r in records if r.status == 'present'])
attendance_rate = (present / total) * 100 if total > 0 else 0
```

---

## Next Steps

1. ✅ Database tables created
2. ✅ Models defined with relationships
3. ✅ API endpoints ready
4. 📋 Seed your database with real data
5. 🎥 Connect face recognition system to API
6. 📊 Create dashboard to display statistics
7. 📲 Build frontend UI for management

---

## Troubleshooting

### "relation does not exist"

- Run `python Back_end/init_db.py` again to create tables

### Connection refused

- Check PostgreSQL is running: `psql -U postgres`
- Verify credentials in `postgreSQL/config.py`

### Foreign key constraint fails

- Ensure parent record exists before creating child record
- Example: Create User before Subject (which references User)

### Face embedding issues

- Store embeddings as binary: `embedding.astype(np.float32).tobytes()`
- Retrieve: `np.frombuffer(face_data.face_embedding, dtype=np.float32)`

---

## Files Modified/Created

- ✅ `Back_end/app.py` - Updated with all 9 models
- ✅ `Back_end/init_db.py` - Database initialization script
- ✅ `Back_end/api_endpoints.py` - Complete API endpoints
- 📄 This guide document

---

**Setup Complete! Your attendance system is ready to use.** 🎉
