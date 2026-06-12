# PostgreSQL Storage & Usage Summary

## Overview

Your project uses **PostgreSQL** as the primary relational database to store structured data like user information, student records, and system metadata. **Redis** is used separately for fast vector search on face embeddings.

---

## 1. DATABASE CONNECTION & CONFIGURATION

### Config Location: [`Back end/postgreSQL/config.py`](Back%20end/postgreSQL/config.py)

```python
# Connection Details
DB_USER = "postgres"
DB_PASSWORD = "Seth123"
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "flaskdb"

# Database URI for Flask-SQLAlchemy
SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
```

**Key Details:**

- Uses **Flask-SQLAlchemy** as the ORM (Object-Relational Mapping)
- Dependency: `psycopg2-binary==2.9.0` connects Python to PostgreSQL
- Database driver: PostgreSQL on `localhost:5432`

---

## 2. HOW POSTGRESQL IS INITIALIZED

### Location: [`Back end/app.py`](Back%20end/app.py) - Lines 397-465

The `init_db()` function runs when the app starts:

```python
def init_db():
    """Initialize database with default users and ensure schema is up-to-date."""
    with app.app_context():
        # 1. Creates all tables from model definitions
        db.create_all()

        # 2. Adds migrations/schema updates if needed
        # (e.g., adding student_code column if it doesn't exist)

        # 3. Seeds default users if database is empty
        if User.query.first() is None:
            # Creates 3 default users (lecturer, header admin, etc.)
            db.session.add(user)
            db.session.commit()
```

**When called:**

- Automatically executed when you run: `python Back_end/app.py`
- Creates tables if they don't exist
- Seeds default users on first run only

---

## 3. DATABASE MODELS & TABLES

Flask-SQLAlchemy automatically creates these tables in PostgreSQL:

### **Table 1: USERS (Lecturers & Admins)**

```
Columns:
- id (Integer, Primary Key)
- phoneNumber (String, Unique, Indexed)
- password_hash (String) - Hashed using bcrypt
- role (String) - "lecturer", "header", "admin"
- name (String)
- email (String, Unique)
- created_at (DateTime) - Auto timestamp

Usage in Code:
- User login/authentication
- Instructor management
- Staff administration
```

**Note:** Additional tables (STUDENTS_info, SUBJECTS, ROOMS, SCHEDULE, ATTENDANCE, etc.) have been removed and will be redesigned later.

---

## 4. CONNECTION IN app.py

### Location: [`Back end/app.py`](Back%20end/app.py) - Lines 1-30

```python
from flask_sqlalchemy import SQLAlchemy
import postgreSQL.config as config

# Configure Flask app with PostgreSQL connection
app.config['SQLALCHEMY_DATABASE_URI'] = config.SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)  # ← This creates the connection

# Now you can use:
# - db.session.add(user)      # Add new record
# - db.session.commit()        # Save changes
# - db.session.query(User)...  # Query data
```

---

## 8. KEY API ENDPOINTS THAT USE POSTGRESQL

| Endpoint                     | Method | Action                | Database Operation                      |
| ---------------------------- | ------ | --------------------- | --------------------------------------- |
| `/api/login`                 | POST   | User authentication   | Query `User` table by phone             |
| `/api/students`              | POST   | Register new student  | Insert into `STUDENTS_info`             |
| `/api/current_user`          | GET    | Get logged-in user    | Query session (cached)                  |
| `/api/capture_face`          | POST   | Upload face photo     | Store temporary data in Redis           |
| `/api/finalize_registration` | POST   | Complete registration | Query `StudentInfo`, update Redis index |

---

## 6. DEPENDENCIES

### Poetry/Requirements (`requirements.txt`)

```
# Core Flask + PostgreSQL
Flask==2.3.0
Flask-SQLAlchemy==3.0.0
SQLAlchemy==2.0.0
psycopg2-binary==2.9.0

# Redis & Vector Search
redis==4.5.0

# Security
bcrypt==4.0.0
werkzeug.security  # Hashing passwords
```

---

## 7. QUICK START COMMANDS

### 1. Ensure PostgreSQL is running:

```bash
# On Windows (if installed as service)
# Should be auto-running, or start via Windows Services

# On Mac/Linux
sudo service postgresql start
```

### 2. Create the database:

```bash
psql -U postgres -c "CREATE DATABASE flaskdb;"
```

### 3. Run your Flask app (auto-initializes DB on first run):

```bash
cd "Back end"
python app.py
```

---

## 8. IMPORTANT SECURITY NOTES

⚠️ **Current Security Issues:**

- Hardcoded database credentials in `config.py`
- Should use environment variables instead

### Recommended Fix:

```python
# Use .env file
load_dotenv()
DB_PASSWORD = os.getenv("DB_PASSWORD", "Seth123")  # Read from environment
```

And create a `.env` file:

```
DB_USER=postgres
DB_PASSWORD=your_actual_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=flaskdb
```

---

## 9. STORAGE SUMMARY

| Data Type        | Storage Location         | Purpose              |
| ---------------- | ------------------------ | -------------------- |
| User credentials | PostgreSQL `users` table | Login authentication |

_Other tables to be designed and implemented later._ 5. KEY API ENDPOINTS THAT USE POSTGRESQL

| Endpoint            | Method | Action              | Database Operation          |
| ------------------- | ------ | ------------------- | --------------------------- |
| `/api/login`        | POST   | User authentication | Query `User` table by phone |
| `/api/logout`       | GET    | User logout         | Clear session               |
| `/api/current_user` | GET    | Get logged-in user  | Query session (cached)      |
