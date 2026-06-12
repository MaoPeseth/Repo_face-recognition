# PostgreSQL Storage & Usage Summary

## Overview

Your project uses **PostgreSQL** as the primary relational database to store structured data like user information. This guide explains the organized file structure for database management.

---

## PROJECT STRUCTURE

Your database code is organized in a clean, modular way:

```
Back end/
│
├── app.py                          # 🌐 WEB SERVER (Flask routes, business logic)
│
└── postgreSQL/                     # 🗄️ DATABASE LAYER
    ├── __init__.py                 # Package initialization
    ├── config.py                   # Database connection configuration
    ├── models.py                   # Database model definitions
    ├── db_init.py                  # Database initialization & seeding
    └── redis_db.py                 # Redis operations (future)
```

**Design Philosophy:** Clean separation of concerns

- **app.py**: Only handles web routes and HTTP endpoints
- **postgreSQL/**: All database logic centralized here

---

## 1. DATABASE CONNECTION & CONFIGURATION

### File: [`Back end/postgreSQL/config.py`](Back%20end/postgreSQL/config.py)

Contains database connection details:

```python
DB_USER = "postgres"
DB_PASSWORD = "Seth123"
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "flaskdb"

SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
SQLALCHEMY_TRACK_MODIFICATIONS = False
```

**Key Details:**

- Driver: `psycopg2-binary` connects Python to PostgreSQL
- ORM: Flask-SQLAlchemy handles SQL operations
- Connection: PostgreSQL running on `localhost:5432`

---

## 2. DATABASE MODELS

### File: [`Back end/postgreSQL/models.py`](Back%20end/postgreSQL/models.py)

Defines the database table structure:

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()  # Initialize here, bind to app in app.py

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    phoneNumber = db.Column(db.String(20), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())
```

**When adding new tables:**

1. Create a new Model class in `models.py`
2. Run `python app.py` → `db.create_all()` creates the table automatically

---

## 3. DATABASE INITIALIZATION

### File: [`Back end/postgreSQL/db_init.py`](Back%20end/postgreSQL/db_init.py)

Handles database setup and seeding:

```python
def init_database(app):
    """Initialize the database with all tables and default data"""
    with app.app_context():
        db.create_all()  # ← Creates all tables

        if User.query.first() is None:
            seed_default_users()  # ← Seeds 3 default users on first run
```

**When it runs:**

- Automatically called from `app.py` on startup
- Creates tables if they don't exist
- Seeds 3 default users (only on first run)

---

## 4. WEB APPLICATION

### File: [`Back end/app.py`](Back%20end/app.py)

Clean Flask server focused on HTTP routing:

```python
# Import database components
from postgreSQL.models import db, User
from postgreSQL.db_init import init_database, find_user

app = Flask(__name__, static_folder="../Front end")

# Bind database to app
db.init_app(app)

# Routes (only business logic here)
@app.route("/api/login", methods=["POST"])
def api_login():
    # Uses find_user() from postgreSQL/db_init.py
    user = find_user(phone, password)
    ...
```

**What app.py contains:**

- ✅ Flask initialization
- ✅ HTTP routes (@app.route)
- ✅ Business logic (login, video feed)
- ❌ NO database models (in models.py)
- ❌ NO database config (in config.py)
- ❌ NO database initialization code (in db_init.py)

---

## 5. DATABASE TABLE: USERS

### Columns:

- `id` (Integer, Primary Key)
- `phoneNumber` (String, Unique, Indexed) - Login credential
- `password_hash` (String) - Hashed using bcrypt
- `role` (String) - "lecturer", "header", "admin"
- `name` (String) - Full name
- `email` (String, Unique) - Email address
- `created_at` (DateTime) - Auto-timestamp

### Usage:

- User login/authentication
- Lecturer management
- Admin operations

---

## 6. API ENDPOINTS

| Endpoint            | Method | Function           | Database Operation                   |
| ------------------- | ------ | ------------------ | ------------------------------------ |
| `/api/login`        | POST   | User login         | Query User by phone, verify password |
| `/api/logout`       | GET    | Logout             | Clear session                        |
| `/api/current_user` | GET    | Get logged-in user | Retrieve from session                |

---

## 7. QUICK START

### 1. Ensure PostgreSQL is running:

```bash
# Windows: PostgreSQL should auto-run as service
# Verify: Open pgAdmin or run psql -U postgres
```

### 2. Create the database:

```bash
psql -U postgres -c "CREATE DATABASE flaskdb;"
```

### 3. Run Flask app (auto-initializes database):

```bash
cd "Back end"
python app.py
```

**Output:**

```
✓ Database tables created/verified
✓ Default users created in PostgreSQL database
🌐 Server running at: http://0.0.0.0:5000
```

---

## 8. HOW TO ADD A NEW TABLE

**Step 1:** Create a Model in `postgreSQL/models.py`

```python
class Subject(db.Model):
    __tablename__ = 'subjects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)
```

**Step 2:** Run Flask app

```bash
python app.py
```

**Step 3:** Table is automatically created!

---

## 9. SECURITY NOTES

⚠️ **Current Issues:**

- Hardcoded credentials in `config.py`

✅ **Recommended Fix:**
Use environment variables with `.env` file:

```python
# config.py
load_dotenv()
DB_PASSWORD = os.getenv("DB_PASSWORD")
```

Create `.env` file:

```
DB_USER=postgres
DB_PASSWORD=your_actual_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=flaskdb
SECRET_KEY=your-super-secret-key
```

---

## 10. FILE SUMMARY

| File          | Purpose                                          |
| ------------- | ------------------------------------------------ |
| `config.py`   | Database connection details                      |
| `models.py`   | Define database tables as Python classes         |
| `db_init.py`  | Initialize database, seed data, helper functions |
| `app.py`      | Web server, HTTP routes, business logic          |
| `__init__.py` | Package initialization, exports                  |
