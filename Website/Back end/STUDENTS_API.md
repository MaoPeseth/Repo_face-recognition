# Student Management API Documentation

## Overview

The Student API allows you to manage student records in both **PostgreSQL** (permanent storage) and **Redis** (quick lookup for face recognition).

---

## Database Structure

### STUDENTS_info Table (PostgreSQL)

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

### Redis Structure

```
Key: student:{student_id}
Value: name_en

Example:
  student:1 → "John Doe"
  student:2 → "Jane Smith"
```

**Why Redis?** Face recognition system uses Redis for instant name lookup during live camera feed.

---

## API Endpoints

### 1. CREATE Student

`POST /api/students`

**Request:**

```json
{
  "name_en": "John Doe",
  "name_kh": "ចន ដូ",
  "year": 2024,
  "contact": "0123456789"
}
```

**Response (201 Created):**

```json
{
  "success": true,
  "message": "Student created successfully",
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

**Also stored in Redis:**

```
student:1 → "John Doe"
```

---

### 2. GET All Students

`GET /api/students`

**Response (200 OK):**

```json
{
  "success": true,
  "students": [
    {
      "student_id": 1,
      "name_en": "John Doe",
      "name_kh": "ចន ដូ",
      "year": 2024,
      "contact": "0123456789"
    },
    {
      "student_id": 2,
      "name_en": "Jane Smith",
      "name_kh": "ជេន ស្មីថ",
      "year": 2024,
      "contact": "0987654321"
    }
  ]
}
```

---

### 3. GET Single Student

`GET /api/students/{student_id}`

**Response (200 OK):**

```json
{
  "success": true,
  "student": {
    "student_id": 1,
    "name_en": "John Doe",
    "name_kh": "ចន ដូ",
    "year": 2024,
    "contact": "0123456789"
  }
}
```

**Response (404 Not Found):**

```json
{
  "success": false,
  "message": "Student not found"
}
```

---

### 4. UPDATE Student

`PUT /api/students/{student_id}`

**Request (all fields optional):**

```json
{
  "name_en": "John Updated",
  "year": 2025,
  "contact": "0111111111"
}
```

**Response (200 OK):**

```json
{
  "success": true,
  "message": "Student updated successfully",
  "student": {
    "student_id": 1,
    "name_en": "John Updated",
    "name_kh": "ចន ដូ",
    "year": 2025,
    "contact": "0111111111"
  }
}
```

**Note:** If `name_en` is updated, Redis is automatically updated:

```
student:1 → "John Updated"  # New value
```

---

### 5. DELETE Student

`DELETE /api/students/{student_id}`

**Response (200 OK):**

```json
{
  "success": true,
  "message": "Student deleted successfully"
}
```

**Deleted from:**

- PostgreSQL (STUDENTS_info table)
- Redis (student:{student_id} key)

---

## Redis Integration

### Automatic Redis Operations

When you create a student:

```bash
POST /api/students
```

**Redis automatically stores:**

```
SET student:1 "John Doe"
```

When you update the student name:

```bash
PUT /api/students/1
Body: { "name_en": "John Updated" }
```

**Redis automatically updates:**

```
SET student:1 "John Updated"
```

When you delete a student:

```bash
DELETE /api/students/1
```

**Redis automatically deletes:**

```
DEL student:1
```

### Face Recognition Uses Redis

During live camera feed (video_feed endpoint), face recognition does:

```python
# 1. Detect face and get embedding
embedding = face.normed_embedding

# 2. Search Redis for similar faces
result = redis.FT.SEARCH(...)

# 3. Get student name from Redis
student_name = redis.get(f"student:{matched_id}")
```

---

## Error Responses

### 400 Bad Request

```json
{
  "success": false,
  "message": "name_en is required"
}
```

### 404 Not Found

```json
{
  "success": false,
  "message": "Student not found"
}
```

### 500 Server Error

```json
{
  "success": false,
  "message": "Error creating student: [error details]"
}
```

---

## Usage Examples

### Using cURL

**Create Student:**

```bash
curl -X POST http://localhost:5000/api/students \
  -H "Content-Type: application/json" \
  -d '{
    "name_en":"John Doe",
    "name_kh":"ចន ដូ",
    "year":2024,
    "contact":"0123456789"
  }'
```

**Get All Students:**

```bash
curl http://localhost:5000/api/students
```

**Get Single Student:**

```bash
curl http://localhost:5000/api/students/1
```

**Update Student:**

```bash
curl -X PUT http://localhost:5000/api/students/1 \
  -H "Content-Type: application/json" \
  -d '{"year": 2025}'
```

**Delete Student:**

```bash
curl -X DELETE http://localhost:5000/api/students/1
```

### Using JavaScript/Fetch

```javascript
// Create student
async function createStudent() {
  const response = await fetch("/api/students", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name_en: "John Doe",
      year: 2024,
      contact: "0123456789",
    }),
  });
  return response.json();
}

// Get all students
async function getStudents() {
  const response = await fetch("/api/students");
  return response.json();
}

// Update student
async function updateStudent(id, data) {
  const response = await fetch(`/api/students/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  return response.json();
}

// Delete student
async function deleteStudent(id) {
  const response = await fetch(`/api/students/${id}`, {
    method: "DELETE",
  });
  return response.json();
}
```

---

## Data Flow

### Create Student

```
Frontend Form
    ↓
POST /api/students
    ↓
Create in PostgreSQL (STUDENTS_info)
    ↓
Store in Redis (student:{id} = name)
    ↓
Return success + student_id
```

### Face Recognition (Video Feed)

```
Camera captures face
    ↓
Extract embedding
    ↓
Search Redis for similar embeddings
    ↓
Get student_id from match
    ↓
Query Redis: GET student:{id}
    ↓
Display name on video
    ↓
Record attendance in PostgreSQL
```

---

## Key Points

✅ **PostgreSQL:** Permanent storage of student records  
✅ **Redis:** Fast lookup (student_id → name_en) for face recognition  
✅ **Auto-sync:** Redis updated automatically on create/update/delete  
✅ **Bilingual:** Support for English and Khmer names  
✅ **Flexible:** All fields except name_en are optional

---

## Troubleshooting

| Error                 | Solution                                  |
| --------------------- | ----------------------------------------- |
| "name_en is required" | Provide name_en field in request          |
| "Student not found"   | Check if student_id exists                |
| Redis not updating    | Ensure Redis is running on localhost:6379 |
| PostgreSQL error      | Check database connection in config.py    |
