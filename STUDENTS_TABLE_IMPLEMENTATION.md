# STUDENTS_info Table Implementation

## ✅ What Was Created

### 1. **PostgreSQL Table: STUDENTS_info**

```sql
CREATE TABLE STUDENTS_info (
  student_id INT PRIMARY KEY AUTO_INCREMENT,
  name_en VARCHAR(100) NOT NULL,
  name_kh VARCHAR(100),
  year INT,
  contact VARCHAR(20),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 2. **Student Model (ORM)**

File: `Back end/postgreSQL/models.py`

```python
class Student(db.Model):
    __tablename__ = 'STUDENTS_info'

    student_id = db.Column(db.Integer, primary_key=True)
    name_en = db.Column(db.String(100), nullable=False)
    name_kh = db.Column(db.String(100), nullable=True)
    year = db.Column(db.Integer, nullable=True)
    contact = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.now())
```

### 3. **REST API Endpoints**

File: `Back end/app.py`

| Endpoint             | Method | Action             |
| -------------------- | ------ | ------------------ |
| `/api/students`      | POST   | Create new student |
| `/api/students`      | GET    | Get all students   |
| `/api/students/<id>` | GET    | Get single student |
| `/api/students/<id>` | PUT    | Update student     |
| `/api/students/<id>` | DELETE | Delete student     |

### 4. **Redis Integration**

Automatic synchronization with Redis for face recognition:

```
PostgreSQL                          Redis
STUDENTS_info                    Student Index
    ↓                                ↓
student_id=1                    student:1
name_en="John Doe"    ←→         "John Doe"
    ↓                                ↓
student_id=2              ←→         student:2
name_en="Jane Smith"              "Jane Smith"
```

---

## 📊 Data Flow

### Create Student

```
POST /api/students
  ├─ PostgreSQL: Insert into STUDENTS_info
  └─ Redis: SET student:{id} name_en
```

### Retrieve Student

```
GET /api/students/{id}
  └─ PostgreSQL: Query STUDENTS_info
```

### Update Student

```
PUT /api/students/{id}
  ├─ PostgreSQL: Update STUDENTS_info
  └─ Redis: SET student:{id} updated_name_en (if name changed)
```

### Delete Student

```
DELETE /api/students/{id}
  ├─ PostgreSQL: Delete from STUDENTS_info
  └─ Redis: DEL student:{id}
```

### Face Recognition (Video Feed)

```
Camera Capture
    ↓
Extract Face Embedding
    ↓
Search Redis for similar vectors
    ↓
Get student_id from match
    ↓
GET student:{id} from Redis
    ↓
Get name_en (Display on video)
    ↓
Query PostgreSQL for full student info (attendance)
```

---

## 🔗 PostgreSQL to Redis Relationship

### How They Connect

| Field            | PostgreSQL        | Redis                   |
| ---------------- | ----------------- | ----------------------- |
| **Primary ID**   | `student_id`      | Key prefix `student:`   |
| **Lookup Value** | `name_en`         | Stored as value         |
| **Purpose**      | Permanent storage | Fast recognition lookup |
| **Update**       | SQL UPDATE        | Automatic via app.py    |

### Example

```python
# When creating a student
student = Student(name_en="John Doe", year=2024)
db.session.add(student)
db.session.commit()  # → PostgreSQL

# Automatically store in Redis
r.set(f"student:{student.student_id}", student.name_en)
# Redis: student:1 → "John Doe"
```

---

## 🚀 Quick Usage

### Create Student via API

```bash
curl -X POST http://localhost:5000/api/students \
  -H "Content-Type: application/json" \
  -d '{
    "name_en": "John Doe",
    "name_kh": "ចន ដូ",
    "year": 2024,
    "contact": "0123456789"
  }'
```

**Response:**

```json
{
  "success": true,
  "student_id": 1,
  "student": {
    "student_id": 1,
    "name_en": "John Doe",
    "name_kh": "ចន ដូ",
    "year": 2024,
    "contact": "0123456789"
  }
}
```

### Verify in Redis

```bash
redis-cli get student:1
# Output: "John Doe"
```

### Verify in PostgreSQL

```bash
psql -U postgres -d flaskdb -c "SELECT * FROM STUDENTS_info WHERE student_id = 1;"
```

---

## 📁 Files Updated/Created

| File              | Change     | Details                       |
| ----------------- | ---------- | ----------------------------- |
| `models.py`       | ✅ Updated | Added Student class           |
| `__init__.py`     | ✅ Updated | Export Student model          |
| `app.py`          | ✅ Updated | Added 5 student API endpoints |
| `STUDENTS_API.md` | ✅ Created | Complete API documentation    |
| `README.md`       | ✅ Updated | Added Student model info      |

---

## 🔑 Key Features

✅ **Bilingual Support**

- `name_en`: English name (required for API)
- `name_kh`: Khmer name (optional)

✅ **Automatic Redis Sync**

- Create → Redis updated automatically
- Update → Redis updated automatically
- Delete → Redis cleaned automatically

✅ **Fast Face Recognition**

- Redis stores student_id → name mapping
- O(1) lookup time for name display

✅ **Complete CRUD Operations**

- Create (POST)
- Read (GET single / GET all)
- Update (PUT)
- Delete (DELETE)

✅ **Error Handling**

- Validates required fields
- Returns meaningful error messages
- Handles database errors gracefully

---

## 🧪 Testing

### Test with Python

```python
from postgreSQL.models import Student, db
from flask import Flask

# Create app context
with app.app_context():
    # Create
    s = Student(name_en="Test", year=2024)
    db.session.add(s)
    db.session.commit()

    # Read
    student = Student.query.get(1)
    print(student.to_dict())

    # Update
    student.name_en = "Updated"
    db.session.commit()

    # Delete
    db.session.delete(student)
    db.session.commit()
```

---

## 📚 Documentation

- **API Details:** See `Back end/STUDENTS_API.md`
- **Database Module:** See `Back end/postgreSQL/README.md`
- **Models:** See `Back end/postgreSQL/models.py`

---

## 🔄 How Face Recognition Uses This

During live camera feed (`/video_feed`):

```python
# 1. Face detected and embedding extracted
emb = face.normed_embedding

# 2. Search Redis for near match
match = redis.FT.SEARCH("idx:faces", query)

# 3. Get student ID from match
student_id = extracted_from_match

# 4. Get name from Redis
name = r.get(f"student:{student_id}")  # "John Doe"

# 5. Display on video frame
cv2.putText(frame, name, ...)

# 6. Query PostgreSQL for full record (if needed for attendance)
student = Student.query.get(student_id)
# Can access: student.name_kh, student.year, etc.
```

---

## ⚙️ Configuration

The Student table integrates with:

- **PostgreSQL** (config.py): Permanent storage
- **Redis** (localhost:6379): Fast lookup
- **Flask** (app.py): API endpoints
- **Models** (models.py): SQLAlchemy ORM definition

No additional configuration needed - everything auto-syncs!
