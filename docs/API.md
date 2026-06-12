# API Documentation

## Base URL

```
http://localhost:5000/api
```

## Response Format

All responses are JSON formatted.

### Success Response

```json
{
  "status": "success",
  "data": {},
  "message": "Operation successful"
}
```

### Error Response

```json
{
  "status": "error",
  "error": "Error code",
  "message": "Detailed error message"
}
```

## Authentication

Most endpoints require JWT token in Authorization header:

```
Authorization: Bearer <your_jwt_token>
```

## Endpoints

### Health Check

**GET** `/health`

Check API server status.

**Response:**

```json
{
  "status": "healthy",
  "message": "API is running"
}
```

---

### Authentication

#### Register

**POST** `/auth/register`

**Request:**

```json
{
  "email": "student@example.com",
  "password": "password123",
  "username": "student_name",
  "year": 1,
  "class": "A"
}
```

**Response:**

```json
{
  "status": "success",
  "user_id": 1,
  "message": "Registration successful"
}
```

#### Login

**POST** `/auth/login`

**Request:**

```json
{
  "email": "student@example.com",
  "password": "password123"
}
```

**Response:**

```json
{
  "status": "success",
  "access_token": "jwt_token_here",
  "user": {
    "id": 1,
    "email": "student@example.com",
    "username": "student_name"
  }
}
```

---

### Face Recognition

#### Register Face

**POST** `/recognition/register`

Register a student's face (requires authentication).

**Headers:**

```
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Body:**

```
image: <face_image_file>
```

**Response:**

```json
{
  "status": "success",
  "embedding_id": 1,
  "message": "Face registered successfully"
}
```

#### Recognize Face

**POST** `/recognition/recognize`

Recognize a face and return matching student(s).

**Headers:**

```
Content-Type: multipart/form-data
```

**Body:**

```
image: <face_image_file>
classroom_id: 1 (optional - filter by classroom)
```

**Response:**

```json
{
  "status": "success",
  "matches": [
    {
      "user_id": 1,
      "username": "student_name",
      "confidence": 0.95,
      "embedding_id": 1
    }
  ]
}
```

---

### Attendance

#### Record Attendance

**POST** `/attendance`

Record student attendance (usually called after recognition).

**Request:**

```json
{
  "user_id": 1,
  "classroom_id": 1,
  "timestamp": "2024-04-02T10:30:00"
}
```

**Response:**

```json
{
  "status": "success",
  "attendance_id": 1,
  "message": "Attendance recorded"
}
```

#### Get Attendance Records

**GET** `/attendance?classroom_id=1&date=2024-04-02`

Get attendance records for filtering.

**Response:**

```json
{
  "status": "success",
  "records": [
    {
      "id": 1,
      "user_id": 1,
      "username": "student_name",
      "classroom_id": 1,
      "timestamp": "2024-04-02T10:30:00",
      "present": true
    }
  ]
}
```

---

### Students (Lecturer access)

#### Get All Students

**GET** `/students?classroom_id=1`

**Response:**

```json
{
  "status": "success",
  "students": [
    {
      "id": 1,
      "username": "student_name",
      "email": "student@example.com",
      "year": 1,
      "class": "A"
    }
  ]
}
```

#### Update Student

**PUT** `/students/:id`

**Request:**

```json
{
  "username": "new_name",
  "year": 1,
  "class": "B"
}
```

#### Delete Student

**DELETE** `/students/:id`

---

### Classes/Classrooms

#### Get All Classrooms

**GET** `/classrooms`

#### Create Classroom

**POST** `/classrooms`

**Request:**

```json
{
  "name": "Programming 101",
  "year": 1,
  "description": "Introduction to programming"
}
```

---

### Schedule

#### Get Schedule

**GET** `/schedule?classroom_id=1`

**Response:**

```json
{
  "status": "success",
  "schedule": [
    {
      "id": 1,
      "classroom_id": 1,
      "day": "Monday",
      "start_time": "10:00",
      "end_time": "12:00",
      "subject": "Programming"
    }
  ]
}
```

---

### Camera Control (Future)

#### List Cameras

**GET** `/camera/list`

#### Start Recognition

**POST** `/camera/:id/start-recognition`

#### Stop Recognition

**POST** `/camera/:id/stop-recognition`

---

### Dashboard (Lecturer)

#### Get Dashboard Summary

**GET** `/dashboard/summary?date=2024-04-02`

**Response:**

```json
{
  "status": "success",
  "data": {
    "total_students": 30,
    "present_today": 28,
    "absent_today": 2,
    "attendance_rate": 0.93
  }
}
```

---

## Error Codes

| Code | Message      | Description              |
| ---- | ------------ | ------------------------ |
| 400  | Bad Request  | Invalid input data       |
| 401  | Unauthorized | Missing or invalid token |
| 403  | Forbidden    | No permission            |
| 404  | Not Found    | Resource not found       |
| 409  | Conflict     | Resource already exists  |
| 500  | Server Error | Internal server error    |

---

## Rate Limiting

- **Default**: 100 requests per minute per IP
- **High usage**: Contact support for higher limits

---

## Versioning

Current API version: `v1`

Future breaking changes will increment the version in the URL path: `/api/v2/...`
