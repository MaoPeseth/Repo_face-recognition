# Flask Project Refactoring Summary

## Overview

This document explains the complete refactoring of the Flask face recognition project into a clean, maintainable structure with factory pattern, blueprints, and proper separation of concerns.

---

## Files Created

### 1. **extensions.py** (New)

**Purpose:** Centralize all Flask extensions to avoid circular imports

**Contains:**

- `db` - SQLAlchemy instance
- `migrate` - Flask-Migrate instance
- `redis_client` - Redis connection
- `init_redis()` - Initialize Redis with config
- `get_redis()` - Get Redis client globally

**Why:** Prevents circular import issues that were common in the old structure. Extensions are initialized but not bound to app until `create_app()` is called.

---

### 2. **config.py** (New - Top Level)

**Purpose:** Centralized configuration management loading from `.env`

**Contains:**

- `Config` base class with all settings
- `DevelopmentConfig`, `ProductionConfig`, `TestingConfig` for different environments
- Database URI construction
- Redis connection settings
- Camera configuration

**Key Settings:**

- `SECRET_KEY` - Flask session encryption key (MUST be set in .env)
- `SQLALCHEMY_DATABASE_URI` - PostgreSQL connection string
- `REDIS_HOST/PORT` - Redis connection settings
- `CAMERA_INDEX`, `FACE_RECOGNITION_THRESHOLD`, `FPS_SMOOTHING` - Camera settings

**Why:** Centralizes all configuration in one place, making it easy to:

- Change settings across environments
- Use environment variables for secrets
- Support multiple deployment scenarios

---

### 3. **decorators.py** (New)

**Purpose:** Custom Flask decorators for route protection

**Contains:**

- `@login_required` - Protects routes that require authentication

**Usage:**

```python
@students_bp.route("/students", methods=["POST"])
@login_required
def register_student():
    # Only accessible if user is logged in
```

**Why:** Provides consistent authentication across all protected routes without code duplication.

---

### 4. **routes/**init**.py** (New)

**Purpose:** Package initialization for routes blueprints

**Exports:** `auth_bp`, `students_bp`, `camera_bp`

---

### 5. **routes/auth.py** (New)

**Purpose:** Authentication routes blueprint

**Routes:**

- `POST /api/login` - Authenticate user, create session
- `POST /api/logout` - Clear user session
- `GET /api/current_user` - Get logged-in user data

**Functions:**

- `find_user(phone, password)` - Query User by phone and verify password

**Why:** Separates authentication logic into its own module for maintainability.

---

### 6. **routes/students.py** (New)

**Purpose:** Student management blueprint with authentication

**Routes:**

- `POST /api/students` - Register new student (@login_required)
- `POST /api/capture_face` - Capture face for registration (@login_required)
- `POST /api/finalize_registration` - Finalize registration (@login_required)

**Process Flow:**

1. Student registration → Stores in PostgreSQL + Redis
2. Face capture → Extracts embedding, stores temporarily
3. Finalize registration → Averages embeddings, saves to Redis index

**Why:** Organizes all student-related operations into one module. All routes require authentication.

---

### 7. **routes/camera.py** (New)

**Purpose:** Camera and video streaming blueprint

**Routes:**

- `GET /video_feed` - Stream live camera with face recognition (PUBLIC)
- `GET /camera<room_code>` - Load camera page (@login_required)

**Functions:**

- `generate_frames()` - Generator for MJPEG streaming with face recognition
- `get_model()` - Lazy-load InsightFace model

**Why:** Separates camera logic from core app. Video feed is public (needed for HTML <img> tags), camera page requires auth.

---

### 8. **app.py** (Refactored)

**Purpose:** Main application factory and entry point

**New Structure - App Factory Pattern:**

```python
def create_app(config_name="development"):
    # 1. Create Flask instance
    app = Flask(...)

    # 2. Load configuration
    app.config.from_object(config)
    app.secret_key = app.config["SECRET_KEY"]

    # 3. Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    init_redis(...)

    # 4. Setup app context
    with app.app_context():
        db.create_all()
        init_default_users()
        create_hnsw_index()
        verify_redis_health()

    # 5. Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(camera_bp)

    # 6. Add static routes
    @app.route("/")
    @app.route("/<path:filename>")

    # 7. Add error handlers
    @app.errorhandler(404)
    @app.errorhandler(500)

    # 8. Add health check
    @app.route("/health")
```

**Benefits:**

- ✅ Testable - Can create multiple app instances for testing
- ✅ Configurable - Different configs for dev/prod/test
- ✅ No circular imports - Extensions initialized separately
- ✅ Structured - Clear initialization sequence

**Why:** Factory pattern is Flask best practice for maintainability and testability.

---

### 9. **alembic.ini** (New)

**Purpose:** Alembic migration configuration

**Key Settings:**

- `script_location = migrations` - Location of migration scripts
- Database connection and logging configuration

**Why:** Required for Flask-Migrate to manage database schema changes.

---

### 10. **migrations/env.py** (New)

**Purpose:** Alembic environment configuration

**Functions:**

- Configures database connectivity
- Imports app config and models
- Runs migrations online/offline

**Why:** Allows Alembic to understand the Flask app structure and apply migrations.

---

### 11. **migrations/script.py.mako** (New)

**Purpose:** Template for auto-generated migration files

**Why:** Alembic uses this template when creating new migration files.

---

### 12. **migrations/versions/001_initial_schema.py** (New)

**Purpose:** Initial database migration

**Creates:**

- `users` table with correct schema
- `STUDENTS_info` table with RFC-specified column sizes:
  - `student_id VARCHAR(50)`
  - `name_en VARCHAR(100)`
  - `name_kh VARCHAR(100)`
  - `contact VARCHAR(100)`

**Why:** Ensures database schema matches models.py and can be version controlled.

---

### 13. **.env.example** (Updated)

**Purpose:** Template for environment variables

**Variables:**

```
FLASK_ENV=development
SECRET_KEY=...
DB_USER=postgres
DB_PASSWORD=...
DB_HOST=localhost
DB_PORT=5432
DB_NAME=flaskdb
REDIS_HOST=localhost
REDIS_PORT=6379
CAMERA_INDEX=0
FACE_RECOGNITION_THRESHOLD=0.4
FPS_SMOOTHING=0.9
```

**Why:** Documents all required environment settings for new developers.

---

### 14. **requirements.txt** (Updated)

**Added:** `Flask-Migrate==4.0.4`

**Why:** Required for database migration management.

---

## Files Modified

### 1. **postgreSQL/models.py** (Updated)

**Change:** Import from `extensions` instead of `database`

```python
# OLD
from .database import db

# NEW
from extensions import db
```

**Why:** Models now use the centralized extensions module instead of local database.py

---

### 2. **postgreSQL/database.py** (Deprecated)

**Status:** Can be deleted - functionality moved to `extensions.py`

**Why:** No longer needed as db is created in extensions.py

---

## Unused Logic - What Was Kept

✅ **Face Recognition:** All InsightFace embedding logic intact
✅ **Redis Vector Search:** KNN face matching code preserved  
✅ **Face Capture Flow:** Registration to averaging preserved
✅ **Authentication:** User login/logout/role validation intact
✅ **Static Files:** Front end/ serving preserved

---

## Security Improvements

### 1. **SECRET_KEY Management**

- BEFORE: Hardcoded in code as fallback
- AFTER: Loaded from `.env` file, must be explicitly set

### 2. **Database credentials**

- BEFORE: Partially in .env but not fully structured
- AFTER: All DB credentials in config.py, loaded from .env

### 3. **Protected Routes**

- BEFORE: No centralized protection mechanism
- AFTER: `@login_required` decorator on all student/camera routes

---

## Environment Setup

### Required steps:

1. **Install new dependencies:**

```bash
pip install -r requirements.txt
```

2. **Copy `.env.example` to `.env`:**

```bash
cp .env.example .env
```

3. **Update `.env` with your settings:**

```
FLASK_ENV=development
SECRET_KEY=generate-a-secure-key-here
DB_PASSWORD=your-actual-db-password
REDIS_HOST=your-redis-host
REDIS_PORT=6379
```

4. **Apply migrations:**

```bash
flask db upgrade
```

5. **Run the app:**

```bash
python app.py
```

---

## Running the Application

### Development:

```bash
python app.py
```

### With Flask CLI:

```bash
export FLASK_APP=app.py
flask run
```

### With Gunicorn (Production):

```bash
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

---

## Database Migrations

### Create a new migration:

```bash
flask db migrate -m "Add new column to students table"
```

### Apply migrations:

```bash
flask db upgrade
```

### Revert to previous version:

```bash
flask db downgrade
```

### View migration history:

```bash
flask db current
flask db history
```

---

## Project Structure (After Refactoring)

```
Back end/
├── app.py                          # Factory & entry point
├── config.py                       # Configuration
├── extensions.py                   # Extensions (db, redis, migrate)
├── decorators.py                   # Custom decorators
├── requirements.txt                # Updated with Flask-Migrate
├── .env                            # Environment variables (git ignored)
├── .env.example                    # Template for env vars
├── alembic.ini                     # Migration config
├── postgreSQL/
│   ├── __init__.py
│   ├── models.py                   # Updated imports
│   ├── database.py                 # Deprecated
│   └── config.py                   # Old config (deprecated)
├── redis/
│   ├── redis_db.py                 # Face embedding logic (unchanged)
│   └── Register.py
├── Insighface/
│   ├── face_model.py               # Face recognition (unchanged)
│   └── test.py
├── routes/
│   ├── __init__.py
│   ├── auth.py                     # Login/logout/current_user
│   ├── students.py                 # Student registration/face capture
│   └── camera.py                   # Video feed/camera pages
├── migrations/
│   ├── env.py                      # Alembic environment
│   ├── script.py.mako              # Migration template
│   ├── __init__.py
│   └── versions/
│       └── 001_initial_schema.py    # Initial schema
└── ...other files
```

---

## Testing the Refactored App

### 1. Test Authentication:

```bash
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"phoneNumber":"0123456789","password":"lecturer123"}'
```

### 2. Test Protected Route (should fail without login):

```bash
curl -X GET http://localhost:5000/api/current_user
```

### 3. Test Health Check:

```bash
curl http://localhost:5000/health
```

### 4. Test Video Feed:

```
Navigate to http://localhost:5000/video_feed in browser
```

---

## Troubleshooting

### Issue: "circular import detected"

- ✅ FIXED: All extensions now in `extensions.py`

### Issue: Missing SECRET_KEY

- ✅ FIXED: Must be in `.env` file, no hardcoded fallback in app.py

### Issue: Redis connection failed

- Health check will show `redis: "error: ..."`
- Ensure Redis is running: `redis-cli ping`

### Issue: Database tables don't exist

- Run: `flask db upgrade`

### Issue: "No such module 'extensions'"

- Ensure you're running from `Back end/` directory
- Check `.env` file exists

---

## Next Steps / Recommendations

### 1. Add Request Validation

```python
from flask_marshmallow import Marshmallow
```

### 2. Add Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 3. Add CORS Properly

```python
from flask_cors import CORS
CORS(app)
```

### 4. Add Rate Limiting

```python
from flask_limiter import Limiter
limiter = Limiter(app)
```

### 5. Add API Documentation

```python
from flasgger import Swagger
```

---

## Summary

This refactoring provides:

- ✅ Clean separation of concerns
- ✅ Testable app factory pattern
- ✅ Protected routes with @login_required
- ✅ Centralized configuration
- ✅ Database migrations with Flask-Migrate
- ✅ No circular imports
- ✅ All face recognition logic preserved
- ✅ Better maintainability
- ✅ Production-ready structure

The application is now ready for:

- Team collaboration
- Automated testing
- Multiple environments (dev/staging/prod)
- Easy scaling and deployment
