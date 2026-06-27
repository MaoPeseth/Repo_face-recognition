# Flask-Migrate Guide

## Overview

Flask-Migrate helps you manage database schema changes in version control. It uses Alembic under the hood.

---

## Common Commands

### 1. Apply Pending Migrations

```bash
flask db upgrade
```

- Applies all pending migrations to your database
- Safe to run multiple times (idempotent)
- Run this after pulling code with new migrations

### 2. Create a New Migration

```bash
flask db migrate -m "Add new column to students table"
```

- Auto-detects schema changes based on your models
- Creates a new migration file in `migrations/versions/`
- **IMPORTANT:** Always review the generated migration before applying

### 3. Revert Last Migration

```bash
flask db downgrade
```

- Reverts the most recent migration
- Useful if migration caused issues

### 4. View Current Schema Version

```bash
flask db current
```

- Shows which migration version the database is at

### 5. View Migration History

```bash
flask db history
```

- Shows all migrations in order
- Useful for understanding what changes were made

### 6. View Future Migrations

```bash
flask db heads
```

- Shows migrations not yet applied

---

## Workflow: Making a Schema Change

### Example: Add `email` column to STUDENTS_info table

**Step 1: Update your model**

```python
# In postgreSQL/models.py

class Student(db.Model):
    __tablename__ = "STUDENTS_info"

    # ... existing fields ...
    email = db.Column(db.String(120), nullable=True)  # NEW FIELD
```

**Step 2: Create migration**

```bash
flask db migrate -m "Add email field to students table"
```

This generates a new file like:

```
migrations/versions/002_add_email_field_to_students_table.py
```

**Step 3: Review the migration**

```python
def upgrade() -> None:
    op.add_column('STUDENTS_info', sa.Column('email', sa.String(length=120), nullable=True))

def downgrade() -> None:
    op.drop_column('STUDENTS_info', 'email')
```

**Step 4: Apply the migration**

```bash
flask db upgrade
```

**Step 5: Commit to version control**

```bash
git add migrations/versions/002_*
git commit -m "Add email field to students"
```

---

## Writing Manual Migrations

If auto-detection doesn't work, you can write migrations manually:

**Example: Create a new table**

```python
"""Add attendance table

Revision ID: 003_add_attendance_table
Revises: 002_add_email_field_to_students_table
"""
from alembic import op
import sqlalchemy as sa

revision = '003_add_attendance_table'
down_revision = '002_add_email_field_to_students_table'

def upgrade() -> None:
    op.create_table(
        'attendance',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('student_id', sa.String(length=50), nullable=False),
        sa.Column('attendance_date', sa.DateTime(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['student_id'], ['STUDENTS_info.student_id'])
    )
    op.create_index('ix_attendance_date', 'attendance', ['attendance_date'])

def downgrade() -> None:
    op.drop_index('ix_attendance_date', 'attendance')
    op.drop_table('attendance')
```

---

## Troubleshooting

### Problem: Migration fails with "table already exists"

```
sqlalchemy.exc.ProgrammingError: table "users" already exists
```

**Solution:**

- The table exists but migration hasn't been recorded
- Run: `flask db stamp head`
- This marks the current schema as applied without re-creating tables

### Problem: "No such table: alembic_version"

```
sqlalchemy.exc.OperationalError: no such table: alembic_version
```

**Solution:**

- Initialize migration history: `flask db stamp 001_initial_schema`
- Or create database and tables: `flask db upgrade`

### Problem: Conflict between two migrations

```
Multiple head revisions created (e.g., 002_xxx and 002_yyy)
```

**Solution:**

```bash
# Check conflicting heads
flask db heads

# Merge them manually
flask db merge -m "Merge parallel migrations"
```

### Problem: Auto-migration not detecting changes

**Solution:**

- Write the migration manually
- Some changes (like renaming columns) need manual migration code

---

## Best Practices

### 1. ✅ Always Review Generated Migrations

```bash
flask db migrate -m "description"
# REVIEW the file before applying
flask db upgrade
```

### 2. ✅ Write Descriptive Migration Names

```bash
# GOOD
flask db migrate -m "Add unique constraint to email column"

# BAD
flask db migrate -m "fix"
```

### 3. ✅ Include Both Upgrade and Downgrade

```python
def upgrade() -> None:
    # How to apply the change
    op.add_column('table', sa.Column('new_field', sa.String(100)))

def downgrade() -> None:
    # How to revert the change
    op.drop_column('table', 'new_field')
```

### 4. ✅ Keep Migrations Atomic

```python
# DON'T make unrelated changes in one migration
def upgrade() -> None:
    # GOOD: One logical change
    op.add_column('users', sa.Column('last_login', sa.DateTime()))
```

### 5. ✅ Test Upgrades and Downgrades

```bash
# Apply
flask db upgrade

# Verify it works
# ... test application ...

# Revert to test downgrade
flask db downgrade

# Reapply
flask db upgrade
```

### 6. ✅ Commit Migrations to Version Control

```bash
git add migrations/versions/
git commit -m "Add attendance table migration"
```

---

## Deployment Checklist

Before deploying to production:

- [ ] All migrations are tested locally
- [ ] `downgrade()` functions are implemented for all migrations
- [ ] Team has reviewed all migration changes
- [ ] Database backup is created
- [ ] Deployment plan includes rollback strategy

**Safe Deployment Process:**

```bash
# 1. Backup production database
pg_dump mydb > backup.sql

# 2. Apply migrations to staging
flask db upgrade

# 3. Run tests on staging
pytest

# 4. If staging passes, apply to production
flask db upgrade
```

---

## Useful Links

- [Flask-Migrate Documentation](https://flask-migrate.readthedocs.io/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLAlchemy Column Types](https://docs.sqlalchemy.org/en/20/core/types.html)

---

## Example Migrations in This Project

See `migrations/versions/` for examples:

- `001_initial_schema.py` - Creates users and STUDENTS_info tables

---

## Need Help?

Check current status:

```bash
flask db current
flask db history
flask db heads
```

View pending migrations:

```bash
flask db migrate --autogenerate -m "Check if changes needed"
```
