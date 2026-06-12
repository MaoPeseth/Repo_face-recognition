# Database Schema Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         USERS (Lecturers/Admins)                        │
│                                                                         │
│  user_id (PK)  │  name  │  role  │  email  │  phoneNumber  │ password  │
└────────────────────────┬────────────────────────────────────────────────┘
                         │
                         │ lecturer_id (FK)
                         │
        ┌────────────────▼────────────────┐
        │          SUBJECTS               │
        │                                 │
        │  subject_id (PK)                │
        │  subject_name                   │
        │  lecturer_id (FK) ─────┘        │
        └────────┬─────────┬──────┬───────┘
                 │         │      │
                 │         │      │ subject_id (FK)
                 │         │      │
                 │         │      └──────────────┐
                 │         │                     │
   ┌─────────────▼─────────▼──────┐  ┌──────────▼─────────────┐
   │      ENROLLMENT              │  │   SCHEDULE           │
   │  enrollment_id (PK)         │  │  schedule_id (PK)    │
   │  student_id (FK) ────┐      │  │  subject_id (FK) ────┘
   │  subject_id (FK) ────├──────┘  │  room_id (FK)        │
   │                      │         │  day_of_week         │
   │                      │         │  start_time          │
   │                      │         │  end_time            │
   └──────────────────────┘         └──────┬────────────────┘
                                           │
                                           │ room_id (FK)
        ┌──────────────────────────────────▼────────────────┐
        │                    ROOMS                          │
        │                                                   │
        │  room_id (PK)                                    │
        │  ip_address (camera)                             │
        └──────────────────────────────────┬────────────────┘
                                           │
                               ┌───────────┴───────────┐
                               │                       │
        ┌──────────────────────▼──────┐  ┌────────────▼─────────┐
        │       ATTENDANCE           │  │  SCHEDULEOVERRIDE    │
        │  attendance_id (PK)        │  │  override_id (PK)    │
        │  student_id (FK) ────┐     │  │  subject_id (FK)     │
        │  subject_id (FK) ────┤     │  │  room_id (FK)        │
        │  room_id (FK) ────────┤     │  │  date                │
        │  date                 │     │  │  start_time          │
        │  time                 │     │  │  end_time            │
        │  status               │     │  │  reason              │
        │  recorded_at          │     │  └──────────────────────┘
        └──────────────┬────────┘     │
                       │              │
                       │              │
        ┌──────────────▼──────────────┘
        │
    ┌───▼─────────────────────────────────┐
    │     STUDENTS_info                   │
    │  student_id (PK)                   │
    │  name_en                           │
    │  name_kh                           │
    │  year                              │
    │  contact                           │
    │                                    │
    │  Referenced by:                    │
    │  - ENROLLMENT (student_id)         │
    │  - ATTENDANCE (student_id)         │
    │  - STUDENT_FACE_REDIS (student_id)│
    └───┬────────────────────────────────┘
        │
        │ student_id (FK)
        │
    ┌───▼──────────────────────────────────┐
    │    STUDENT_FACE_REDIS               │
    │  id (PK)                            │
    │  student_id (FK)                    │
    │  face_embedding (binary)            │
    │  updated_at                         │
    └────────────────────────────────────┘
```

## Relationships Summary

| Parent Table  | FK Column  | Child Table        | Reference   |
| ------------- | ---------- | ------------------ | ----------- |
| USERS         | user_id    | SUBJECTS           | lecturer_id |
| SUBJECTS      | subject_id | ENROLLMENT         | subject_id  |
| SUBJECTS      | subject_id | SCHEDULE           | subject_id  |
| SUBJECTS      | subject_id | ATTENDANCE         | subject_id  |
| SUBJECTS      | subject_id | SCHEDULEOVERRIDE   | subject_id  |
| STUDENTS_info | student_id | ENROLLMENT         | student_id  |
| STUDENTS_info | student_id | ATTENDANCE         | student_id  |
| STUDENTS_info | student_id | STUDENT_FACE_REDIS | student_id  |
| ROOMS         | room_id    | SCHEDULE           | room_id     |
| ROOMS         | room_id    | ATTENDANCE         | room_id     |
| ROOMS         | room_id    | SCHEDULEOVERRIDE   | room_id     |

## Table Interaction Flow

```
USERS (Lecturer creates courses)
  ↓
  └─→ SUBJECTS (Contains course info)
      ├─→ ENROLLMENT ←─ STUDENTS_info (Students take courses)
      ├─→ SCHEDULE (Regular class times)
      ├─→ SCHEDULEOVERRIDE (Class changes)
      ├─→ ROOMS (Lecture hall)
      └─→ ATTENDANCE (Track presence in class)

STUDENTS_info
  ├─→ ENROLLMENT (Courses enrolled)
  ├─→ ATTENDANCE (Attendance records)
  └─→ STUDENT_FACE_REDIS (Face embeddings for recognition)
```

## Data Flow Example

```
1. Admin creates USERS (lecturer)
   ↓
2. Lecturer creates SUBJECTS
   ↓
3. Admin creates ROOMS (with IP camera)
   ↓
4. Admin creates STUDENTS_info
   ↓
5. Admin enrolls students via ENROLLMENT
   ↓
6. Admin creates SCHEDULE for each subject in a room
   ↓
7. Face recognition system processes students
   ↓
8. Camera captures face → Embedding stored in STUDENT_FACE_REDIS
   ↓
9. Face matched to STUDENTS_info → ATTENDANCE record created
   ↓
10. Reports pulled from ATTENDANCE table
```

## Face Recognition Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                    Camera in Room (A101)                    │
└──────────────────────┬──────────────────────────────────────┘
                       │ Captures face image
                       ▼
        ┌──────────────────────────────────────┐
        │   Face Recognition Model             │
        │   - Extracts face embedding          │
        │   - Compares with STUDENT_FACE_REDIS │
        └──────────────┬───────────────────────┘
                       │ Match found
                       ▼
        ┌──────────────────────────────────────┐
        │   Look up STUDENTS_info by match     │
        │   Determine current SCHEDULE         │
        │   Determine active SUBJECT           │
        └──────────────┬───────────────────────┘
                       │ Create record
                       ▼
        ┌──────────────────────────────────────┐
        │   Record to ATTENDANCE table:        │
        │   - student_id                       │
        │   - subject_id                       │
        │   - room_id                          │
        │   - date & time                      │
        │   - status: 'present'/'late'         │
        └──────────────────────────────────────┘
```
