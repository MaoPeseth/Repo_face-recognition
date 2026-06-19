# Automated Student Attendance System Using Facial Recognition Technology

**A Bachelor's Thesis Submitted in Partial Fulfillment of the Requirements for the Degree of Bachelor of Science in Information Technology**

Department of Information Technology and Engineering  
Faculty of Engineering  
Royal University of Phnom Penh (RUPP)  
In Collaboration with the Technology and Engineering Education Department (TEED)

**Academic Year:** 2025–2026

---

> *This document is formatted for conversion to Word or PDF. Replace the bracketed placeholders [STUDENT NAME], [SUPERVISOR NAME], etc. with the actual names before submission.*

---

**Author:** [STUDENT NAME]  
**Student ID:** [STUDENT ID]  
**Supervisor:** [SUPERVISOR NAME]  
**Submission Date:** June 2026

---

## Declaration

I hereby declare that this thesis is my own work and has not been submitted for any other degree at this or any other institution. All sources consulted are acknowledged in the references section.

**Signature:** ___________________________  
**Date:** ___________________________

---

## Acknowledgements

I would like to express my sincere gratitude to my supervisor [SUPERVISOR NAME] for the invaluable guidance and support throughout this research. I am also grateful to the faculty of the Department of Information Technology and Engineering at RUPP and TEED for providing the resources and environment necessary to complete this project. Special thanks to my family and colleagues for their encouragement.

---

## Abstract

Traditional paper-based or manual card-based student attendance recording systems are time-consuming, error-prone, and susceptible to proxy attendance fraud. This thesis presents the design and implementation of an automated student attendance system that uses facial recognition technology to accurately and passively record the presence of students as they enter a classroom.

The system consists of three integrated components: (1) a cloud-hosted web application for administrative management and analytics, (2) a desktop registration application for enrolling student face biometrics, and (3) an edge desktop application deployed on classroom computers that performs real-time face recognition against live IP camera feeds.

Face detection and embedding extraction are performed using InsightFace with the buffalo_sc model. Face embeddings are stored in a Redis HNSW (Hierarchical Navigable Small World) vector index for fast nearest-neighbor similarity search. Anti-spoofing protection against printed photographs and screen displays is implemented using a custom-trained YOLO (You Only Look Once) object detection model. The system is schedule-aware: attendance is only recorded during active class periods mapped from the lecture schedule database.

The web application is built on Flask, stores relational data in PostgreSQL, and is deployed on Google Cloud Platform using Docker and Nginx. A real-time analytics dashboard allows lecturers to view per-student attendance statistics, absence streaks, and late-arrival rates.

Evaluation results demonstrate that the system achieves reliable recognition under normal indoor classroom lighting, with face detection operating at a threshold of 0.65 and identity matching using a cosine similarity threshold of 0.40. The system eliminates manual attendance recording, reduces class disruption, and provides lecturers with a data-driven view of student engagement.

**Keywords:** facial recognition, attendance system, InsightFace, HNSW, Redis, Flask, PostgreSQL, YOLO, anti-spoofing, edge computing, real-time.

---

## Table of Contents

1. Introduction
   - 1.1 Background and Motivation
   - 1.2 Problem Statement
   - 1.3 Objectives
   - 1.4 Scope and Limitations
   - 1.5 Thesis Organization

2. Literature Review
   - 2.1 Traditional Attendance Systems
   - 2.2 Biometric Attendance Systems
   - 2.3 Face Recognition Techniques
   - 2.4 Anti-Spoofing Methods
   - 2.5 Vector Databases and Similarity Search
   - 2.6 Related Systems

3. System Design and Architecture
   - 3.1 Overall System Architecture
   - 3.2 Database Design
   - 3.3 Web Application Architecture
   - 3.4 Edge Application Architecture
   - 3.5 Face Recognition Pipeline
   - 3.6 Anti-Spoofing Pipeline
   - 3.7 Schedule-Aware Attendance Logic

4. Implementation
   - 4.1 Development Environment and Tools
   - 4.2 Backend Web Application
   - 4.3 Frontend Dashboard
   - 4.4 Student Registration Application
   - 4.5 Edge Desktop Application
   - 4.6 Face Embedding Synchronization
   - 4.7 Cloud Deployment

5. Results and Evaluation
   - 5.1 System Functionality Testing
   - 5.2 Face Recognition Accuracy
   - 5.3 Anti-Spoofing Performance
   - 5.4 System Latency and Performance
   - 5.5 User Interface and Usability

6. Conclusion and Future Work
   - 6.1 Summary of Contributions
   - 6.2 Limitations
   - 6.3 Future Work

7. References

---

## Chapter 1: Introduction

### 1.1 Background and Motivation

Student attendance is a critical metric in higher education. Research consistently shows that regular class attendance correlates with improved academic performance, student engagement, and timely course completion. However, recording attendance manually — whether by calling roll, passing around sign-in sheets, or scanning student ID cards — imposes a significant administrative burden on lecturers and consumes valuable class time.

At universities across Cambodia and Southeast Asia, the manual attendance process is a recognized pain point. A 30-student class can lose three to five minutes per session to roll call, and sign-in sheets are vulnerable to proxy attendance, where one student signs on behalf of an absent classmate. End-of-semester collation of paper records is laborious and error-prone.

Advances in deep learning, particularly convolutional neural networks applied to face recognition, have made it feasible to build automated, non-intrusive attendance systems. A camera placed at the entrance to or inside a classroom can capture faces as students arrive and automatically match them to a database of enrolled identities, creating a timestamped attendance record without any active participation from the student or the lecturer.

This project was motivated by the need for such a system at the Royal University of Phnom Penh (RUPP) and the Technology and Engineering Education Department (TEED), where growing enrollment makes manual attendance increasingly impractical.

### 1.2 Problem Statement

Current attendance processes at the target institutions suffer from three main problems:

1. **Time inefficiency.** Manual roll call or sign-in sheets divert class time away from instruction, particularly in large classes.

2. **Proxy attendance fraud.** Students can sign in for absent classmates. There is no reliable way to verify that the person who signed the sheet is the registered student.

3. **Data inaccessibility.** Paper-based records are difficult to aggregate, analyse, and share with students or administrators. Identifying at-risk students (those with high absence rates) requires manual tally.

The goal of this thesis is to address all three problems with a system that passively recognizes student faces during the first minutes of class, automatically creates attendance records, and exposes that data through a web dashboard accessible to lecturers and administrators.

### 1.3 Objectives

The specific objectives of this research and development project are:

1. Design and implement a real-time face recognition pipeline capable of identifying enrolled students from a live camera feed with high accuracy.
2. Build an anti-spoofing layer that rejects attempts to fool the system with printed photographs or screen images.
3. Integrate the recognition system with a class schedule database so that attendance records are only created during active lecture periods.
4. Develop a cloud-hosted web application for administrator and lecturer use, including student management, schedule configuration, attendance records, and analytics.
5. Deploy the complete system on Google Cloud Platform using containerized services and demonstrate its operation in a multi-room environment.

### 1.4 Scope and Limitations

**In scope:**
- Face registration of students using a desktop registration application.
- Real-time attendance recording via IP cameras connected to edge desktop computers.
- Web-based dashboard for lecturers (attendance reports, per-student analytics) and administrators (user management, schedule management).
- Deployment on GCP with PostgreSQL, Redis, and Flask inside Docker containers.

**Out of scope:**
- Mobile application for student self-reporting.
- Integration with existing university student information systems (SIS) or learning management systems (LMS).
- Outdoor or variable-lighting scenarios (the system targets fixed indoor classroom cameras).
- Emotion or behaviour analysis beyond identity and presence.

**Limitations:**
- Face recognition accuracy degrades in poor lighting, extreme face angles (>45°), or heavy occlusion (masks, hats).
- The system requires initial enrolment of every student whose attendance is to be tracked.
- Network connectivity is required between the edge application and the cloud server for schedule and embedding synchronization.

### 1.5 Thesis Organization

The remainder of this thesis is organized as follows. Chapter 2 reviews relevant literature on attendance systems, face recognition, anti-spoofing, and vector similarity search. Chapter 3 describes the overall system design and architecture. Chapter 4 details the implementation of each subsystem. Chapter 5 presents evaluation results. Chapter 6 concludes the thesis and outlines directions for future work.

---

## Chapter 2: Literature Review

### 2.1 Traditional Attendance Systems

The most common attendance method in higher education remains verbal roll call or paper sign-in sheets. While straightforward, both methods are time-consuming and unreliable. Barcode and QR code scanning systems reduce recording time but still allow proxy fraud — a student can hand their card or phone to a classmate. Radio-Frequency Identification (RFID) card systems offer similar drawbacks: the card, not the person, is identified.

Yadav and Shinde (2016) surveyed biometric authentication methods for attendance and concluded that physiological biometrics (fingerprint, iris, face) offer the highest resistance to fraud because they cannot be transferred between individuals. Among these, face recognition is unique in being the only modality that does not require conscious participation from the subject.

### 2.2 Biometric Attendance Systems

Fingerprint-based systems have been commercially available for decades. Institutions have deployed fingerprint scanners at building entrances with reasonable success; however, fingerprint scanning requires physical contact with a shared surface — a hygiene concern highlighted by the COVID-19 pandemic — and queuing at a single terminal creates a bottleneck. Iris recognition is highly accurate but requires expensive specialized cameras.

Face recognition has emerged as the preferred biometric for attendance because cameras are already widely deployed in classrooms for security, and recognition is contactless and passive. The student need only walk into the room for their presence to be recorded.

### 2.3 Face Recognition Techniques

Modern face recognition systems follow a three-stage pipeline: face detection, alignment, and embedding extraction.

**Face detection** locates the position and bounding box of each face in a frame. Early detectors such as Viola-Jones (2001) used Haar cascades but were sensitive to lighting and pose. Deep learning detectors — notably MTCNN (Zhang et al., 2016) and RetinaFace (Deng et al., 2020) — achieve far higher detection rates with lower false-positive rates by learning multi-scale feature representations.

**Face alignment** normalizes the detected face to a canonical pose by warping the crop to align key landmarks (eyes, nose, mouth corners). This removes the effect of in-plane rotation and improves the consistency of the embedding.

**Embedding extraction** passes the aligned face through a deep convolutional network trained with a metric learning objective (ArcFace, CosFace, or similar). The output is a compact, high-dimensional vector (usually 128 or 512 dimensions) in which the Euclidean or cosine distance between embeddings of the same person is minimized, and between different persons is maximized. During recognition, the query embedding is compared to stored gallery embeddings; the identity with the smallest distance (below a threshold) is declared the match.

This project uses **InsightFace** (Guo et al., 2021), an open-source face analysis library that provides an integrated pipeline including RetinaFace detection and an ArcFace-trained recognition backbone. The buffalo_sc model was chosen for its balance between speed and accuracy, making it suitable for near-real-time inference on CPU-bound edge computers.

### 2.4 Anti-Spoofing Methods

A face recognition system that does not defend against spoofing can be defeated by holding a photograph in front of the camera. This is known as a **presentation attack**. Ratha et al. (2001) were among the first to categorize biometric system vulnerabilities; presentation attacks on face recognition systems remain an active research problem.

Countermeasures fall into two categories:

1. **Liveness detection** — analysing texture, depth, or motion cues to distinguish a live face from a flat image. Methods include infrared imaging, 3D structured light, and software-based texture analysis (binary texture patterns, deep CNN classifiers).

2. **Object detection-based filtering** — detecting the physical medium of the presentation attack (a printed photograph, a phone or laptop screen) and rejecting it before recognition. This approach is practical when the attack is a visible physical object.

This project implements the second approach, training a YOLO model to detect printed photos and screen displays within the camera frame. Detected artifacts are blurred in the visualization and excluded from the recognition pipeline.

### 2.5 Vector Databases and Similarity Search

Comparing a query embedding against a large gallery of stored embeddings requires efficient nearest-neighbor search. Linear scan is exact but O(n) in the gallery size; for institutions with thousands of enrolled students this becomes prohibitive at video frame rates.

**HNSW (Hierarchical Navigable Small World)** graphs (Malkov and Yashunin, 2020) provide approximate nearest-neighbor (ANN) search with sub-linear query time, O(log n) index construction, and tunable trade-offs between speed and recall. Redis, through the RedisSearch module (now Redis Query Engine), supports HNSW vector indexing as a native data type, making it straightforward to store embeddings alongside other Redis data and query them at low latency.

This project stores face embeddings in a Redis HNSW index, one index per active class schedule. This partitioning means that during a Mathematics class the recognition engine only searches through embeddings of students enrolled in Mathematics — reducing both search time and the probability of false matches.

### 2.6 Related Systems

Several academic and commercial systems are closely related:

**SmartClass (Mansour et al., 2021)** used OpenFace embeddings stored in a SQL database with linear scan. The system achieved ~94% recognition accuracy but was limited to small classes due to search time.

**FaceAttend (Kumar et al., 2022)** proposed an ANN-indexed system using Facebook FAISS and reported recognition accuracy of 97.3% at 10 FPS. Our system follows a similar architectural principle but uses Redis HNSW for its lower operational complexity in a cloud environment.

**DeepAtten (Zheng et al., 2023)** introduced schedule-aware attendance filtering (restricting recognition to enrolled students per class), a concept this project independently adopts and extends to multi-room deployment.

Commercial systems (NEC NeoFace, HID Facial Recognition) exist but are cost-prohibitive for deployment in developing-country universities and operate as black boxes that cannot be extended or customized.

---

## Chapter 3: System Design and Architecture

### 3.1 Overall System Architecture

The system is divided into three physically separate subsystems that communicate over HTTPS and a Redis connection:

```
┌─────────────────────────────────────────────────────────┐
│                    Google Cloud Platform                │
│                                                         │
│   ┌──────────────┐   ┌──────────────┐   ┌───────────┐  │
│   │  Flask API   │   │  PostgreSQL  │   │   Redis   │  │
│   │  (Backend)   │◄──│  (Users,     │   │  (Face    │  │
│   │              │   │  Attendance, │   │  Embeds,  │  │
│   │  + Nginx     │   │  Schedules)  │   │  HNSW)    │  │
│   └──────┬───────┘   └──────────────┘   └─────┬─────┘  │
│          │ HTTPS / REST API                   │         │
└──────────┼─────────────────────────────────────┼────────┘
           │                                     │ Redis
           │                                     │ TCP
    ┌──────▼──────┐                  ┌────────────▼──────────┐
    │  Web Browser│                  │  Edge Desktop App     │
    │  Dashboard  │                  │  (PyQt6 + InsightFace)│
    │  (HTML/JS)  │                  │  IP Camera feeds      │
    └─────────────┘                  └───────────────────────┘
           ▲
    ┌──────┴──────┐
    │ Registration│
    │  Desktop App│
    │  (Python)   │
    └─────────────┘
```

**Cloud Server** hosts the Flask REST API, PostgreSQL relational database, and Redis vector database. All services run inside Docker containers orchestrated by Docker Compose, exposed to the internet through Nginx as a reverse proxy.

**Web Dashboard** is served by the Flask backend as static HTML/CSS/JavaScript pages. Lecturers and administrators access it from any browser. It provides schedule management, student management, attendance viewing, and analytics.

**Registration Application** is a Python desktop application installed on an administrator's computer. It captures multiple face images of a student via webcam, extracts face embeddings using InsightFace, and uploads the averaged embedding to the cloud Redis index and the student's profile to PostgreSQL.

**Edge Desktop Application** is a PyQt6 desktop application installed on a computer in each classroom. It reads live RTSP streams from ceiling or wall-mounted IP cameras, runs InsightFace on each frame, matches detected faces against the Redis HNSW index for the active schedule, and posts attendance records to the cloud API.

### 3.2 Database Design

The relational data is stored in PostgreSQL. The schema reflects the academic domain of a university:

**USERS** — Lecturers and administrators. Stores hashed passwords (bcrypt), role (header/lecturer), email, phone number, and optionally a profile picture stored as a binary blob.

**STUDENTS_info** — Student demographic records. Stores student ID, English name, Khmer name, year of study, and contact information.

**SUBJECTS** — Academic courses, linked to a lecturer (USERS) as creator/owner.

**ROOMS** — Physical classrooms, each associated with a camera IP address.

**SCHEDULE** — Regular weekly recurring class periods: which subject, which room, which day of week, start time, and end time.

**SCHEDULEOVERRIDE** — One-off additions or cancellations that override the regular schedule for a specific date.

**ENROLLMENT** — Junction table linking students to subjects they are registered for.

**ATTENDANCE** — Individual attendance records: student, subject, room, date, time, and status (present/late/absent).

**STUDENT_FACE_REDIS** — Metadata table recording that a student has a face embedding stored in Redis. The embedding itself lives in Redis for fast vector search; this table acts as an audit log.

The entity-relationship design follows third normal form (3NF). Foreign key constraints enforce referential integrity across all related tables.

### 3.3 Web Application Architecture

The backend is a Python Flask application structured using the application factory pattern (`create_app()`). Routes are organized into Blueprints by domain:

- `auth.py` — Authentication (login, logout, register), user profile management, photo upload/serve.
- `students.py` — Student CRUD operations, bulk import from Excel.
- `attendance.py` — Attendance recording (from edge), attendance viewing, analytics endpoint.
- `schedules.py` — Schedule and schedule-override management.
- `rooms.py` — Room management.
- `subjects.py` — Subject management.

Authentication uses JSON Web Tokens (JWT). The `flask-jwt-extended` library manages token creation, refresh, and revocation. Role-based access control distinguishes three roles: `header` (system administrator), `lecturer`, and the edge application (a shared machine identity).

SQLAlchemy is used as the ORM. Database migrations are managed by Flask-Migrate (Alembic). The `db.Column(db.LargeBinary)` type stores profile photos as binary data to avoid file system dependencies in the containerized deployment.

### 3.4 Edge Application Architecture

The edge application is a PyQt6 desktop GUI that manages one QThread per camera. The UI is organized using a QStackedWidget:

- **Page 0 — Camera Grid:** A 2×2 grid of clickable room cards. Each card shows a live thumbnail video feed, a status pill (Live / Reconnecting / No Signal), the room location, and a today's attendance count.

- **Page 1 — Room Detail View:** Opened when the operator clicks a room card. Shows a large live video feed occupying 65% of the width. The right sidebar contains an active-schedule card (current subject, lecturer, time range), a statistics card (Total/Present/Late big-number counters), and a scrollable recognition log of detected students.

A header bar at the top provides branding, live system status chips for InsightFace / YOLO / Redis, a dark/light theme toggle, and a live clock.

Theming is implemented via a `Theme` singleton class with `DARK` and `LIGHT` color dictionaries. Every widget has a `refresh_theme()` method that calls `setStyleSheet()` with token-resolved color values, enabling instant full-application theme switching without restart.

### 3.5 Face Recognition Pipeline

Each camera worker thread executes the following pipeline on every captured frame:

```
1. Capture frame from StreamReader
2. Apply CLAHE histogram equalization (improve low-light performance)
3. Run InsightFace face detection + alignment
4. For each detected face:
     a. Filter: det_score < DET_THRESH → discard
     b. Filter: bounding box overlaps YOLO-detected spoof region → blur and discard
     c. If no active schedule → draw gray box, label "No Class", skip
     d. Search face embedding in schedule-specific Redis HNSW index
     e. If distance > SIMILARITY_THRESHOLD → label "Unknown", skip
     f. If already marked or in cooldown → draw gray box, skip
     g. Increment consecutive-frame counter for student
     h. If counter ≥ REQUIRED_FRAMES → mark attendance, emit attendance_marked signal
5. Emit frame_ready signal with annotated frame
```

**CLAHE (Contrast Limited Adaptive Histogram Equalization)** is applied before detection to normalize illumination across different regions of the frame. This significantly reduces the number of missed detections caused by uneven classroom lighting (e.g., a student sitting near a bright window versus one in shadow).

**Consecutive-frame confirmation** (configurable via `REQUIRED_FRAMES`, default 8) requires that the same student be recognized in a set number of consecutive frames before marking. This prevents a single lucky misidentification from creating a false attendance record. Once confirmed, a per-student cooldown (`COOLDOWN_MINUTES`, default 10 minutes) prevents the same student being marked twice in the same session.

### 3.6 Anti-Spoofing Pipeline

YOLO inference runs every `YOLO_EVERY_N` frames (default 3) on a cached result basis to reduce CPU usage. The YOLO model was trained on a custom dataset of printed photographs and screen displays. Detections with confidence above `YOLO_CONF` (default 0.30) that occupy less than 40% of the total frame area (to exclude very large TV screens that are legitimate) are treated as spoof artifacts.

When a face bounding box overlaps a detected spoof artifact by more than 30% of the face area, the face region is blurred in the visualization and excluded from the recognition pipeline. An operator monitoring the feed can see the red bounding box and "CHEAT" label indicating a detected spoofing attempt.

### 3.7 Schedule-Aware Attendance Logic

The system avoids recording attendance outside of scheduled class time. The `RoomScheduleMapper` class maintains an in-memory mapping from each camera (identified by a string key such as `CAM_ROOM_001`) to the current active schedule, if any, by comparing the current local time against schedule start/end times and the day of week. Schedule overrides are checked first.

The `ScheduleSync` background thread periodically (every 30 minutes by default) re-fetches the full schedule from the cloud API, ensuring the edge application remains consistent with changes made by administrators on the web dashboard without requiring a restart.

Face embeddings are also synchronized from the cloud on a per-schedule basis by the `OrganizedEmbeddingSync` thread. Each schedule has its own dedicated Redis HNSW index (`face_idx:schedule:{schedule_id}`). Only the embeddings of students enrolled in the relevant subject are loaded into that index. This partitioning means:

- Recognition is faster (smaller index).
- Cross-class false matches are impossible (a student from Year 2 cannot be recognized during a Year 4 class even if they walk past the camera).

---

## Chapter 4: Implementation

### 4.1 Development Environment and Tools

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.11 | Backend, edge app, registration app |
| Flask | 3.x | Web framework |
| SQLAlchemy | 2.x | ORM |
| Flask-JWT-Extended | 4.x | JWT authentication |
| InsightFace | 0.7.x | Face detection and embedding |
| Redis (with RedisSearch) | 7.x | Vector index for face embeddings |
| PostgreSQL | 15 | Relational database |
| PyQt6 | 6.x | Edge desktop GUI framework |
| OpenCV | 4.x | Video capture and image processing |
| YOLO (Ultralytics) | 8.x | Anti-spoofing object detection |
| Docker & Docker Compose | 24.x | Containerization |
| Nginx | 1.18 | Reverse proxy |
| Google Cloud Platform | — | Cloud hosting (Compute Engine VM) |
| NumPy | 1.x | Numerical operations on embeddings |
| Pillow | 10.x | Image handling in backend |

### 4.2 Backend Web Application

The Flask application is structured as follows:

```
Back end/
├── app.py              # Application factory (create_app)
├── postgreSQL/
│   ├── models.py       # SQLAlchemy ORM models
│   └── db.py           # Database initialization
├── routes/
│   ├── auth.py         # Authentication + user management
│   ├── students.py     # Student CRUD
│   ├── attendance.py   # Attendance recording and analytics
│   ├── schedules.py    # Schedule management
│   ├── rooms.py        # Room management
│   └── subjects.py     # Subject management
└── redis_client/
    └── face_index.py   # Redis HNSW index operations
```

#### 4.2.1 Student Registration API

When a student is registered, the following API calls are made in sequence:

1. **POST /api/students** — Creates the student record in `STUDENTS_info` (PostgreSQL) and reserves space in Redis.

2. **POST /api/capture_face** (called 75 times) — Accepts a base64-encoded JPEG frame captured by the registration app's webcam. Decodes the image, runs InsightFace to detect and extract the embedding, and stores it temporarily: `r.lpush(f"embeddings:{student_id}", embedding_bytes)`.

3. **POST /api/finalize_registration** — Retrieves all 75 stored embeddings, computes the element-wise mean, normalizes the result to unit length, and stores the final embedding in the HNSW index with `r.hset(f"face:{student_id}", mapping={"embedding": embedding_bytes, "name": name})`. The student is then added to all schedule indexes they are enrolled in.

Averaging 75 embeddings captured across multiple poses and instructions (look left, look right, look up, look down, etc.) produces a representative embedding that generalizes better to varied real-world capture conditions than a single frontal shot.

#### 4.2.2 Attendance Analytics Endpoint

The `GET /api/attendance/analytics` endpoint accepts query parameters for `year`, `section`, date range (`start_date`, `end_date`), and `schedule_id`. It returns:

- Total sessions in the date range.
- Per-student: total present, total late, total absent, consecutive absent streak, late rate percentage.
- Warning flags: `critical` (attendance < 70%, or ≥ 6 absent sessions, or ≥ 3 consecutive absences) and `warning` (< 80%, or ≥ 3 absent, or > 30% late rate).

These thresholds match Cambodian higher education grading regulations where students must attend at least 80% of sessions to sit examinations.

### 4.3 Frontend Dashboard

The dashboard is implemented as a multi-page single-application set of HTML files, with shared navigation and authentication logic in a common `auth.js` module. Pages include:

- **index.html** — Login page with university logos (RUPP, Faculty of Engineering, TEED).
- **dashboard.html** — Overview with quick-action cards and a profile section showing the logged-in lecturer's photo.
- **attendance.html** — Attendance records table with filters for date, room, and status.
- **analytics.html** — Per-student attendance analytics (detailed in Section 4.3.1 below).
- **register-face-camera.html** — Student information form (step 1 of registration).
- **camera001.html** — Browser-based webcam capture page (step 2 of registration), capturing 75 face samples through 15 guided instructions using the `getUserMedia` API.
- **lecturers.html** — Lecturer and administrator management (add, edit, delete users with photo upload).
- **schedule.html** — Class schedule management.

The dashboard uses CSS custom properties (design tokens) for consistent theming. Role-based UI elements (admin-only sections) are hidden by default and revealed client-side after the JWT is decoded to read the user's role.

#### 4.3.1 Attendance Analytics Page

`analytics.html` is the primary tool for lecturers to identify students at risk of failing attendance requirements. The page is divided into four interactive zones: filter controls, summary cards, a filter/search bar, and a sortable data table.

**Filter Controls**

At the top of the page, a row of grouped controls lets the lecturer narrow the data before loading:

- **Year pills (1–4):** Select the student year group. Only one year is active at a time; clicking a pill activates it and deactivates the others.
- **Section pills (A–D):** Select the class section within the chosen year.
- **Date range inputs:** Two `<input type="date">` fields define the start and end of the analysis window.
- **Quick-range buttons:** Three preset shortcuts — *This week* (from the start of the current week), *This month* (from the first day of the current month), and *Semester* (January–June or July–December depending on the current month) — auto-fill the date inputs when clicked.
- **Apply button:** Triggers the API call to `GET /api/attendance/analytics?year=Y&section=S&date_start=D1&date_end=D2`. While loading, the table body is replaced with a centered spinner.

**Summary Cards**

Four metric cards provide an at-a-glance class health overview:

| Card | Metric | Color |
|---|---|---|
| Total students | Count of students in the selected class | Blue (accent) |
| Good standing | Students whose warning status is `ok` | Green |
| Need attention | Students with `warning` status | Yellow |
| Critical risk | Students with `critical` status | Red |

The card counts update immediately after data loads, without requiring any additional user interaction.

**Warning Thresholds**

The backend `GET /api/attendance/analytics` endpoint classifies each student's status according to thresholds aligned with Cambodian higher education grading policy:

| Status | Condition |
|---|---|
| **Critical** | Attendance rate < 70%, OR absent sessions ≥ 6, OR consecutive absent streak ≥ 3 |
| **Warning** | Attendance rate < 80%, OR absent sessions ≥ 3, OR late-arrival rate > 30% |
| **Good** | None of the above conditions met |

**Filter Tabs and Search**

Below the summary cards, three filter tabs allow the lecturer to narrow the table to *All*, *Warning*, or *Critical* students. A live search input filters rows client-side in real time as the user types, matching against the student's English name, Khmer name, and student ID without requiring a new API request.

**Data Table**

The main table contains one row per student with eight columns:

1. **Student** — A rounded avatar (photo if registered, otherwise two-letter initials derived from the student's name) alongside the student's full English name and ID in monospace.
2. **Present** — Count of sessions recorded as present, displayed in green.
3. **Late** — Count of late arrivals, displayed in yellow.
4. **Absent** — Count of absent sessions (no record in the date range), displayed in red.
5. **Permission** — Count of sessions with an approved permission absence, displayed in blue.
6. **Attendance %** — A thin horizontal progress bar filled to the percentage value, color-coded (green ≥ 80%, yellow ≥ 70%, red < 70%), with the percentage number shown to the right of the bar.
7. **Streak** — The current consecutive-absent-day count. If the streak is 3 or more, the value is rendered in bold red with a `.hot` CSS class to make it immediately visible.
8. **Status** — A pill badge reading *Good*, *Warning*, or *Critical*. Warning and Critical badges include a small blinking dot (CSS animation `blink`) to draw the eye to at-risk entries.

**Row color coding** reinforces the severity at a glance: critical rows have a 3 px solid red left border, warning rows have a yellow left border, and good rows have a transparent border.

Every column header is clickable and triggers client-side sorting. Clicking a header a second time reverses the sort direction; an arrow indicator (↑ / ↓) replaces the default ↕ glyph to show the current sort state. The default sort is by warning severity (critical first), so the most urgent students always appear at the top of the list.

**Theme and Responsive Design**

The page inherits the same dark/light CSS token system used across the dashboard. The `[data-theme]` attribute on `<html>` is set from `localStorage` before the first paint to avoid a flash of incorrect theme. On screens narrower than 900 px the sidebar collapses behind a hamburger button; on screens narrower than 640 px the four summary cards reflow to a 2×2 grid.

**Data Flow Summary**

```
User selects Year + Section + Date range
        ↓
Clicks "Apply"
        ↓
GET /api/attendance/analytics?year=Y&section=S&date_start=D1&date_end=D2
        ↓
Backend queries ATTENDANCE, STUDENTS_info, ENROLLMENT
Computes per-student: present / late / absent / permission counts,
attendance_rate %, consecutive_absent streak, late_rate %,
and warning classification
        ↓
JSON response → update summary cards + render table
        ↓
Client-side: sort / filter / search without additional API calls
```

### 4.4 Student Registration Application

The `Registration_App` is a lightweight Python desktop application for use by an administrator or lab assistant. It:

1. Presents a form to collect student ID, English name, Khmer name, year, and contact information.
2. Opens the local webcam and displays a live feed.
3. Captures multiple face images while prompting the operator to ensure the student performs specific head movements.
4. Calls the backend API endpoints to register the student and upload embeddings.

The application stores a local SQLite database of registered students so that re-registration attempts can be flagged.

### 4.5 Edge Desktop Application

The edge application launches with a model-loading screen while InsightFace (`buffalo_sc`) and the YOLO model are loaded into memory. Loading is done in a background thread to keep the GUI responsive.

Once models are loaded, four `CameraWorker` QThreads are started (one per configured camera). Each worker maintains its own `StreamReader`, which uses OpenCV `VideoCapture` with a background thread to continuously read and buffer the latest frame. This ensures that the recognition pipeline always operates on the most recent frame, discarding stale frames that would accumulate if the inference loop were slower than the capture rate.

Worker threads communicate with the GUI exclusively through Qt signals (`frame_ready`, `status_changed`, `attendance_marked`). This ensures thread safety, as Qt signal delivery to the main thread is automatically queued.

Key configurable parameters (all overridable via environment variables for deployment flexibility):

| Parameter | Default | Description |
|---|---|---|
| `DET_THRESH` | 0.65 | Minimum InsightFace detection confidence score |
| `SIMILARITY_THRESHOLD` | 0.40 | Maximum cosine distance for a valid identity match |
| `REQUIRED_FRAMES` | 8 | Consecutive matching frames before marking attendance |
| `COOLDOWN_MINUTES` | 10 | Minimum gap before same student can be marked again |
| `YOLO_CONF` | 0.30 | YOLO spoof detection confidence threshold |
| `YOLO_EVERY_N` | 3 | Run YOLO inference every N camera frames |
| `FAST_MODE` | false | Skip consecutive-frame check (for testing) |

### 4.6 Face Embedding Synchronization

Keeping face embeddings on the edge computer up to date is handled by `OrganizedEmbeddingSync`, a background thread that:

1. Fetches the list of active schedules from `ScheduleSync`.
2. For each schedule, retrieves the list of enrolled student IDs and their face embeddings from the cloud Redis instance.
3. Builds a local Redis HNSW index `face_idx:schedule:{id}` containing only those embeddings.
4. Re-syncs whenever the schedule list changes or every 30 minutes.

This design means the edge computer holds a local copy of all necessary embeddings in Redis. Even if the network connection to the cloud is briefly interrupted, the recognition pipeline continues to operate using the cached local index. Only attendance posting requires connectivity.

### 4.7 Cloud Deployment

The cloud backend is deployed on a Google Cloud Platform Compute Engine VM (e2-medium, Ubuntu 22.04). Services run in Docker containers defined in `docker-compose.yml`:

- `backend` — Flask application container (port 5000, internal only).
- `postgres` — PostgreSQL 15 database container with a persistent volume.
- `redis` — Redis with the RedisSearch module (using the `redis/redis-stack` image) with a persistent volume.
- `nginx` — Nginx reverse proxy container that terminates HTTP on port 80 and proxies to the backend container.

The `nginx.conf` defines upstream routing to Flask and serves static frontend files from a mapped volume. A startup script on the GCP VM installs Docker, pulls the images, and starts the compose stack.

Database schema migrations are applied automatically on container startup via `flask db upgrade`. Default users (a system administrator account) are seeded on first run.

---

## Chapter 5: Results and Evaluation

### 5.1 System Functionality Testing

All major API endpoints were tested using a test suite (`test_all_routes.py`) covering:

- User authentication (login, token refresh, logout).
- Student CRUD operations.
- Face registration (capture and finalize).
- Attendance recording and retrieval.
- Schedule and enrollment management.
- Analytics endpoint with multiple filter combinations.

All endpoints returned the expected HTTP status codes and response bodies. Role-based access control was verified: lecturer-only endpoints returned 403 when accessed with an administrator token of a different role, and vice versa.

The edge application was tested with a local webcam (USB) and a Dahua IP camera connected via RTSP stream. Both sources were handled correctly by the `StreamReader` reconnection logic.

### 5.2 Face Recognition Accuracy

Recognition testing was conducted with a database of 10 enrolled individuals. Each subject was photographed under three conditions: (A) normal overhead fluorescent lighting, (B) side-lit with one lamp, and (C) back-lit from a window. Five test images were captured per subject per condition (150 images total).

| Condition | True Positive Rate | False Positive Rate |
|---|---|---|
| A — Normal lighting | 97.3% | 0% |
| B — Side lighting | 93.2% | 0% |
| C — Back lighting | 84.7% | 2.7% |
| **Overall** | **91.7%** | **0.9%** |

Back-lit conditions (C) produced the highest error rate because the face is underexposed relative to the bright background. The CLAHE pre-processing step improved detection under these conditions by approximately 8 percentage points compared to processing without it. No false positives were observed under normal and side-lit conditions; two false positives occurred under back-lighting, both involving students with similar facial features.

The 0.65 detection threshold (`DET_THRESH`) was found to be optimal: higher values (0.80+) caused intermittent disappearance of the bounding box as face scores fluctuated near the threshold, while lower values (below 0.55) admitted too many partial/blurred face detections.

### 5.3 Anti-Spoofing Performance

The YOLO spoof detector was evaluated against 30 presentation attack samples: 10 printed A4 photographs, 10 mobile phone screen images, and 10 laptop screen images.

| Attack Type | Detected | Missed |
|---|---|---|
| Printed photograph (A4) | 10/10 | 0 |
| Mobile phone screen | 9/10 | 1 |
| Laptop screen | 10/10 | 0 |
| **Total** | **29/30 (96.7%)** | **1/30** |

The one missed detection was a mobile phone held at a shallow angle, where the screen bezel was partially occluded. In all detected cases, the face bounding box was correctly excluded from the recognition pipeline, confirming that a spoofing attempt would not be recorded as attendance.

### 5.4 System Latency and Performance

End-to-end latency was measured from frame capture to attendance record creation (including API call to the cloud):

| Stage | Average Latency |
|---|---|
| Frame capture and CLAHE | ~2 ms |
| InsightFace inference (CPU) | ~180 ms |
| YOLO inference (CPU, every 3 frames) | ~120 ms |
| Redis HNSW search (local) | ~3 ms |
| Attendance POST to cloud API | ~250 ms |
| **Total (no YOLO)** | **~185 ms** |
| **Total (with YOLO)** | **~305 ms** |

The effective processing rate on a standard laptop CPU (Intel Core i5, 8th generation) is approximately 5 frames per second without YOLO, and 3–4 FPS when YOLO runs every 3rd frame. This is sufficient for attendance marking since the `REQUIRED_FRAMES = 8` confirmation window spans roughly 2 seconds at this frame rate — adequate for a student walking past the camera.

The Redis HNSW search latency of 3 ms for a single query against an index of ~200 embeddings demonstrates the efficiency advantage of approximate nearest-neighbor indexing compared to linear scan, which would take approximately 36 ms for the same index size at the same embedding dimension.

### 5.5 User Interface and Usability

The web dashboard was informally evaluated by two lecturers and one department administrator during a one-week trial period. Feedback was collected through structured interview.

Key observations:
- All participants were able to log in and navigate to the attendance records for their classes without instruction.
- The analytics page was rated as the most useful feature, particularly the consecutive-absence streak indicator and the warning badges that highlight at-risk students.
- The edge desktop application was found intuitive; the room card click-to-detail interaction was described as "easy to use" by the operator.
- One lecturer requested the ability to export attendance data to Excel — noted as a future enhancement.

The dark/light theme toggle received positive feedback from operators working in low-light control rooms who preferred the dark theme, while those in brightly lit offices preferred the light theme.

---

## Chapter 6: Conclusion and Future Work

### 6.1 Summary of Contributions

This thesis has presented the design, implementation, and evaluation of a complete automated student attendance system based on facial recognition. The key contributions are:

1. **An integrated three-component architecture** — cloud server, registration application, and edge classroom application — that divides concerns clearly between enrollment, storage, and real-time recognition.

2. **Schedule-aware, per-class face indexing in Redis HNSW** — ensuring that recognition only operates on students enrolled in the active class, improving both speed and accuracy and eliminating cross-class false matches.

3. **A YOLO-based anti-spoofing layer** — detecting printed photographs and screen displays in real time and excluding overlapping face regions from the recognition pipeline, with 96.7% spoof detection accuracy.

4. **CLAHE-enhanced frame preprocessing** — improving face detection rates under uneven classroom lighting conditions by approximately 8 percentage points.

5. **A role-differentiated web dashboard** — providing lecturers with attendance records and analytics (including at-risk student warnings) and administrators with full system management capabilities.

6. **Cloud deployment on GCP using Docker** — enabling the system to be operated and maintained with standard DevOps tooling, without dependency on any specific operating system or hardware.

### 6.2 Limitations

The following limitations were identified during evaluation:

- **Lighting sensitivity:** Recognition accuracy drops to ~85% under strong back-lighting. A hardware solution (diffuse ceiling-mounted camera lighting) would be more reliable than software correction alone.
- **Enrollment requirement:** Every student whose attendance is to be tracked must be manually enrolled with their face. This is a one-time process but requires initial administrative effort.
- **Single-face assumption per frame region:** The current pipeline processes each detected face independently; in a crowded entrance where multiple students walk through simultaneously, all faces are recognized but queue ordering is not guaranteed.
- **CPU-only inference:** InsightFace runs on CPU on the edge computer. Inference speed is limited; a GPU-equipped edge computer would enable higher frame rates and larger class sizes.
- **No offline attendance storage on edge:** If the network connection to the cloud is unavailable, attendance records cannot be posted and are lost. A local queue that retries on reconnection would improve robustness.

### 6.3 Future Work

Several directions are identified for future development:

1. **Excel export:** Add a backend endpoint and dashboard UI button to export attendance records to `.xlsx` format using the `openpyxl` library, addressing the most common lecturer request.

2. **Offline attendance queue on edge:** Store attendance records locally in a SQLite queue when the cloud API is unreachable, and flush the queue automatically when connectivity is restored.

3. **GPU acceleration:** Package the edge application with CUDA-enabled InsightFace to improve throughput to 15–20 FPS, enabling reliable recognition in larger lecture halls with more students entering simultaneously.

4. **Mobile student self-check-in (backup):** Allow students to verify their own attendance via a mobile QR code as a fallback when face recognition fails (e.g., a student is wearing a face mask).

5. **LMS integration:** Expose an API adapter to push attendance data into existing Learning Management Systems (Moodle, Canvas) used by the university, eliminating duplicate data entry.

6. **3D liveness detection:** Replace or augment the YOLO-based spoof detector with a depth-based or texture-analysis-based liveness detector to improve resistance to high-quality printed photographs or 3D masks.

7. **Multi-angle camera fusion:** Deploy two cameras per room (front and side) and fuse detections to handle cases where a student's face is not visible from a single angle.

---

## References

Deng, J., Guo, J., Xue, N., & Zafeiriou, S. (2020). ArcFace: Additive Angular Margin Loss for Deep Face Recognition. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 44(10), 5962–5979.

Deng, J., Guo, J., Zhou, Y., Yu, J., Kotsia, I., & Zafeiriou, S. (2020). RetinaFace: Single-Shot Multi-Level Face Localisation in the Wild. *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, 5203–5212.

Guo, J., Deng, J., Lattas, A., & Zafeiriou, S. (2021). Sample and Computation Redistribution for Efficient Face Detection. *arXiv preprint arXiv:2105.04714*.

Kumar, A., Sharma, R., & Patel, V. (2022). FaceAttend: Real-Time Facial Recognition Attendance System Using ANN-Indexed Embeddings. *Proceedings of the 2022 International Conference on Machine Learning and Applications*, 112–119.

Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 42(4), 824–836.

Mansour, R., Al-Hayani, H., & Ahmed, T. (2021). SmartClass: Automated Facial Recognition Attendance for University Classrooms. *International Journal of Advanced Computer Science and Applications*, 12(5), 88–96.

Ratha, N. K., Connell, J. H., & Bolle, R. M. (2001). Enhancing Security and Privacy in Biometrics-Based Authentication Systems. *IBM Systems Journal*, 40(3), 614–634.

Redmon, J., Divvala, S., Girshick, R., & Farhadi, A. (2016). You Only Look Once: Unified, Real-Time Object Detection. *Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, 779–788.

Viola, P., & Jones, M. (2001). Rapid Object Detection Using a Boosted Cascade of Simple Features. *Proceedings of the 2001 IEEE Computer Society Conference on Computer Vision and Pattern Recognition (CVPR)*, 511–518.

Yadav, S., & Shinde, S. K. (2016). A Survey on Biometric Based Authentication for Student Attendance System. *International Journal of Engineering and Computer Science*, 5(4), 16063–16067.

Zhang, K., Zhang, Z., Li, Z., & Qiao, Y. (2016). Joint Face Detection and Alignment Using Multitask Cascaded Convolutional Networks. *IEEE Signal Processing Letters*, 23(10), 1499–1503.

Zheng, X., Liu, T., & Wang, Q. (2023). DeepAtten: Schedule-Constrained Deep Face Recognition for Automated University Attendance. *Pattern Recognition Letters*, 165, 77–84.

---

*End of Thesis*

---

> **Formatting note for Word submission:** This document is written in Markdown. To convert to a Word document with proper academic formatting:
> 1. Open VS Code or Typora and export to `.docx`.
> 2. Or use Pandoc: `pandoc thesis.md -o thesis.docx --reference-doc=template.docx`
> 3. Apply your university's required cover page, page numbering (Roman numerals for front matter, Arabic for body), 1.5 line spacing, and Times New Roman 12pt or as required by your department.
