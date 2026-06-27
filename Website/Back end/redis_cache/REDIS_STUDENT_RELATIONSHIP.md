# Redis & PostgreSQL Student Relationship Configuration

## 🔗 DATABASE RELATIONSHIP

### PostgreSQL Table (STUDENTS_info)

```
student_id (PK)  │ name_en        │ name_kh   │ year │ contact
─────────────────┼────────────────┼───────────┼──────┼──────────
      1          │ "John Doe"     │ "ចន ដូ"   │ 2024 │ 0123...
      2          │ "Jane Smith"   │ "ជេន..."  │ 2024 │ 0987...
      3          │ "Mike Johnson" │ "មៃក..."  │ 2024 │ 0555...
```

### Redis Storage (Face Embeddings)

```
Key: person:{student_id}
─────────────────────────────────────────
person:1
  ├─ student_id: "1"
  ├─ name: "John Doe"          ← Copied from name_en
  └─ embedding: [0.45, -0.23, 0.89, ...]

person:2
  ├─ student_id: "2"
  ├─ name: "Jane Smith"
  └─ embedding: [0.12, 0.67, -0.34, ...]

person:3
  ├─ student_id: "3"
  ├─ name: "Mike Johnson"
  └─ embedding: [0.89, 0.12, 0.45, ...]
```

---

## 📊 RELATIONSHIP DIAGRAM

```
┌────────────────────────────────────┐
│    PostgreSQL (STUDENTS_info)      │
├────────────────────────────────────┤
│ student_id   │ name_en             │
│─────────────────────────────────────
│   1          │ "John Doe"          │
│   2          │ "Jane Smith"        │
│   3          │ "Mike Johnson"      │
└────────────────────────────────────┘
         │                   │
         │                   │ (name_en)
         │                   ↓
         │               ┌──────────────┐
         │               │  Redis Hash  │
         │               │  (Text Index)│
         │               └──────────────┘
         │
         └─────────────→ ┌────────────────────────┐
                         │   Redis Hash           │
      (student_id)       │   person:{student_id} │
                         ├────────────────────────┤
                         │ Fields:                │
                         │ - student_id (ref)     │
                         │ - name: name_en        │
                         │ - embedding (vector)   │
                         └────────────────────────┘
```

---

## 🔄 DATA FLOW

### When Creating a Student (via API)

```
1. Frontend POST to /api/students
   {
     "name_en": "John Doe",
     "name_kh": "ចន ដូ",
     "year": 2024,
     "contact": "0123456789"
   }

2. Flask API:
   ├─ Insert into PostgreSQL (STUDENTS_info)
   │  └─ Returns: student_id = 1
   │
   ├─ Store in Redis simple key-value
   │  └─ SET student:1 "John Doe"  (for quick lookup)
   │
   └─ (Wait for face capture...)

3. When face captured:
   ├─ Extract face embedding
   │  └─ NumPy array (512 dimensions)
   │
   └─ Call save_embedding(1, "John Doe", embedding)
      ├─ Store in Redis HASH
      │  └─ person:1 with fields: student_id, name, embedding
      │
      └─ Index in HNSW vector search
         └─ idx:faces (enables fast face similarity search)
```

---

## 💾 REDIS_DB.PY Functions

### 1. save_embedding()

```python
save_embedding(student_id, name_en, embedding)
```

**Stores face embedding with Student_ID and English name**

```python
# Usage:
from redis_db import save_embedding
import numpy as np

student_id = 1
name_en = "John Doe"
face_embedding = np.array([...])  # 512-dimensional vector

success = save_embedding(student_id, name_en, face_embedding)

# Creates in Redis:
# person:1 = {"student_id": "1", "name": "John Doe", "embedding": [...]}
```

---

### 2. update_embedding()

```python
update_embedding(student_id, name_en, embedding)
```

**Update existing student's embedding (if retaking photo)**

```python
# Usage:
update_embedding(1, "John Doe", new_embedding)

# Result: person:1 updated with new embedding
```

---

### 3. get_student_embedding()

```python
get_student_embedding(student_id)
```

**Retrieve student's embedding and name from Redis**

```python
# Usage:
data = get_student_embedding(1)
if data:
    print(data['student_id'])   # 1
    print(data['name'])          # "John Doe"
    print(data['embedding'])     # [0.45, -0.23, ...]
```

---

### 4. delete_student_embedding()

```python
delete_student_embedding(student_id)
```

**Delete student's face embedding when student is deleted**

```python
# Usage:
delete_student_embedding(1)

# Result: person:1 removed from Redis
```

---

### 5. search_similar_faces()

```python
search_similar_faces(embedding, threshold=0.4, limit=1)
```

**Find matching face in database using vector similarity**

```python
# Usage during face recognition:
query_embedding = extract_face_embedding(camera_frame)

matches = search_similar_faces(query_embedding, threshold=0.4)

for match in matches:
    print(f"Found: Student {match['student_id']}")
    print(f"Name: {match['name']}")
    print(f"Similarity: {1 - match['distance']:.2%}")
```

---

## 🔗 FIELD MAPPING

### PostgreSQL → Redis Mapping

| PostgreSQL | Redis                    | Purpose                  |
| ---------- | ------------------------ | ------------------------ |
| student_id | Key prefix (person:{id}) | Unique identifier        |
| name_en    | name field               | Display in recognition   |
| (none)     | embedding field          | Vector similarity search |
| (none)     | student_id field         | Reference back to DB     |

---

## 📈 REDIS STRUCTURE DETAILS

### HNSW Vector Index Configuration

```python
INDEX_NAME = "idx:faces"
VECTOR_DIM = 512              # Face embedding dimensions
DISTANCE_METRIC = "COSINE"    # Similarity metric
PREFIX = "person:"            # Key prefix for indexed data
```

### Index Schema

```
SCHEMA
├─ name (TEXT)
│  └─ Searchable text field (student's English name)
│
└─ embedding (VECTOR)
   ├─ Type: FLOAT32
   ├─ Dimensions: 512
   ├─ Algorithm: HNSW
   └─ Distance Metric: COSINE
```

---

## 🎯 INTEGRATION POINTS

### In app.py (Flask API)

**When creating student:**

```python
# Store name in simple Redis key for quick lookup
r.set(f"student:{new_student.student_id}", name_en)
```

**When registering face:**

```python
# Store embedding in index (via redis_db.py)
from redis.redis_db import save_embedding

save_embedding(student.student_id, student.name_en, embedding)
```

**When updating student:**

```python
# Update both stores
r.set(f"student:{student_id}", updated_name_en)  # Simple key-value
update_embedding(student_id, updated_name_en, embedding)  # Index
```

**When deleting student:**

```python
# Clean up both stores
r.delete(f"student:{student_id}")  # Simple key-value
delete_student_embedding(student_id)  # Index
```

---

## 🔍 FACE RECOGNITION WORKFLOW

### Live Camera Feed

```python
# In generate_frames() from app.py

1. Capture frame from camera

2. Detect face(s) in frame

3. Extract face embedding for each face
   embedding = face.normed_embedding

4. Search Redis for similar faces
   from redis.redis_db import search_similar_faces

   matches = search_similar_faces(embedding, threshold=0.4)

5. If match found:
   student_id = matches[0]['student_id']
   name_en = matches[0]['name']

   # Display on video
   cv2.putText(frame, name_en, position)

6. Record attendance in PostgreSQL
   attendance = Attendance(
       student_id=student_id,
       timestamp=datetime.now(),
       status="present"
   )
   db.session.add(attendance)
   db.session.commit()
```

---

## ✅ CONFIGURATION CHECKLIST

- ✅ PostgreSQL stores permanent student data
  - student_id (Primary Key)
  - name_en (English name)
  - name_kh (Khmer name, optional)
  - Other metadata (year, contact)

- ✅ Redis stores face data linked to Student_ID
  - Key format: person:{student_id}
  - Fields: student_id, name (from name_en), embedding
  - Indexed for fast vector similarity search

- ✅ Simple Redis mapping for quick lookup
  - Key: student:{student_id}
  - Value: name_en
  - Used during face recognition display

- ✅ Automatic synchronization
  - Create student → Stored in both
  - Update name → Both updated
  - Delete student → Deleted from both

- ✅ Vector search index
  - HNSW algorithm for fast similarity
  - COSINE distance metric
  - Enables real-time face recognition

---

## 🚀 EXAMPLE USAGE

### Complete Flow

```python
# 1. Create student (API)
POST /api/students
Body: {"name_en": "John Doe", "year": 2024}

# Result in PostgreSQL:
# INSERT INTO STUDENTS_info (name_en, year) VALUES ('John Doe', 2024)
# → student_id = 1

# Result in Redis:
# SET student:1 "John Doe"


# 2. Capture face (Camera)
# Extract embedding from face detection


# 3. Save embedding (redis_db.py)
save_embedding(1, "John Doe", embedding_array)

# Result in Redis:
# person:1 = {
#   "student_id": "1",
#   "name": "John Doe",
#   "embedding": [0.45, -0.23, ...]
# }


# 4. During live recognition
matches = search_similar_faces(query_embedding)
# Returns: [{"student_id": 1, "name": "John Doe", "distance": 0.15}]


# 5. Display and record
# Show: "John Doe" on video
# Record: Attendance for student_id=1
```

---

## 📚 FILES REFERENCE

| File                    | Role                          |
| ----------------------- | ----------------------------- |
| `postgreSQL/models.py`  | Defines Student table         |
| `postgreSQL/db_init.py` | DB initialization             |
| `redis/redis_db.py`     | Face embedding storage        |
| `app.py`                | API endpoints + orchestration |

---

## 🎓 KEY CONCEPTS

### Why Two Redis Stores?

1. **Simple Key-Value** (student:{id} = name)
   - Fast text lookup
   - Used when we already know the student_id
   - Quick name display

2. **Vector Index** (person:{id} with embedding)
   - Fast similarity search
   - Used when searching by face image
   - Enables real-time recognition

### Performance Benefits

```
Temperature:   PostgreSQL (Warm)  →  Redis L1 (Hot)  → Redis L2 (Fast)
Query Type:    Complex search      Quick lookup      Vector similarity
Response:      Milliseconds         Microseconds      Microseconds
Use Case:      Admin panel         Display name       Face recognition
```
