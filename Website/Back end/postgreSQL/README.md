# PostgreSQL Database Module

This folder contains all database-related code for the Face Recognition Attendance System.

## File Organization

### `config.py`

Database connection configuration. Contains:

- Database credentials
- Connection string (SQLALCHEMY_DATABASE_URI)
- Settings (TRACK_MODIFICATIONS)

**To change database credentials:**
Edit the variables here or use environment variables from `.env`

### `models.py`

Defines the database table structures using SQLAlchemy ORM.

**Current Models:**

- `User` - Lecturers and admins
  - Columns: id, phoneNumber, password_hash, role, name, email, created_at

- `Student` - Student information (linked to Redis for face recognition)
  - Columns: student_id, name_en, name_kh, year, contact, created_at
  - Redis Link: `student:{student_id}` stores `name_en` for fast lookup during face recognition

**To add a new table:**

```python
class YourTable(db.Model):
    __tablename__ = 'your_table'
    id = db.Column(db.Integer, primary_key=True)
    # Add your columns here
```

Then run `python app.py` - the table will be created automatically.

### `db_init.py`

Database initialization and utility functions:

- `init_database(app)` - Creates tables and seeds data
- `seed_default_users()` - Creates 3 default users
- `find_user(phone, password)` - Authenticates users

### `__init__.py`

Makes this folder a Python package. Exports all public functions and classes.

### `redis_db.py` (Future)

Will contain Redis operations for face recognition vector search.

---

## Import Usage in app.py

```python
# Import individual components
from postgreSQL.models import db, User
from postgreSQL.db_init import init_database, find_user
import postgreSQL.config as config

# Or import the package
import postgreSQL
```

---

## Database Initialization Flow

1. **app.py starts** → imports from postgreSQL/
2. **SQLAlchemy initialized** → db.init_app(app)
3. **init_database(app) called** → db.create_all()
4. **Tables created** in PostgreSQL (if don't exist)
5. **Default users seeded** (only on first run)

---

## Adding a New Feature

### Example: Add a Student table

**Step 1** - Edit `models.py`:

```python
class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True)
```

**Step 2** - Rest in `app.py`:

```python
# Import the new model
from postgreSQL.models import db, User, Student

# Use in your routes
@app.route("/api/students", methods=["GET"])
def get_students():
    students = Student.query.all()
    return jsonify([s.to_dict() for s in students])
```

**Step 3** - Run app

```bash
python app.py
# Table created automatically!
```

---

## File Dependencies

```
app.py
  └─→ postgreSQL/
      ├─→ config.py (connection string)
      ├─→ models.py (defines tables)
      └─→ db_init.py (initialization & helpers)
          └─→ models.py (uses User model)
```

---

## Database Operations

### Query Users

```python
from postgreSQL.models import User, db

# Find one user
user = User.query.filter_by(phoneNumber="0123456789").first()

# Find all
all_users = User.query.all()

# Custom query
admins = User.query.filter_by(role="admin").all()
```

### Add New User

```python
from postgreSQL.models import User, db

user = User(
    phoneNumber="0123456789",
    name="John Doe",
    email="john@example.com",
    role="lecturer"
)
user.set_password("password123")
db.session.add(user)
db.session.commit()
```

### Update User

```python
user = User.query.get(1)
user.name = "New Name"
db.session.commit()
```

### Delete User

```python
user = User.query.get(1)
db.session.delete(user)
db.session.commit()
```

---

## Troubleshooting

### "Table already exists" error

- This is normal - it means the table was already created
- Continue running the app normally

### "No such table" error

- Database wasn't initialized
- Run `python app.py` to create all tables

### Password not working

- Passwords are hashed using bcrypt
- Use `user.set_password("new_password")` to set
- Use `user.check_password("password")` to verify

### Import errors

- Ensure you're running from the correct directory
- Check that `__init__.py` exists in this folder
- Verify the import path matches the file structure
