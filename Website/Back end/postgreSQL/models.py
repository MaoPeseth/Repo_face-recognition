"""
Database Models for PostgreSQL
Defines the structure of all database tables
"""

from flask_login import UserMixin

from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model, UserMixin):
    """User model for storing user data in PostgreSQL"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    phoneNumber = db.Column(db.String(20), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    picture      = db.Column(db.LargeBinary, nullable=True)
    picture_mime = db.Column(db.String(50),  nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.now())

    def set_password(self, password):
        """Hash and store password"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify password against hash"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Convert user to dictionary (excluding password hash)"""
        return {
            "id": self.id,
            "phoneNumber": self.phoneNumber,
            "role": self.role,
            "name": self.name,
            "email": self.email,
        }

    def __repr__(self):
        return f"<User {self.name} ({self.role})>"


class Student(db.Model):
    """Student model for storing student information"""
    __tablename__ = "STUDENTS_info"

    student_id   = db.Column(db.String(50), primary_key=True)
    name_en      = db.Column(db.String(100), nullable=False)
    name_kh      = db.Column(db.String(100), nullable=True)
    year         = db.Column(db.Integer, nullable=True)
    section      = db.Column(db.String(10), nullable=True)   # "A", "B", "C"
    contact      = db.Column(db.String(200), nullable=True)
    picture          = db.Column(db.LargeBinary, nullable=True)
    picture_mime     = db.Column(db.String(30),  nullable=True)
    face_registered  = db.Column(db.Boolean, default=False)
    created_at       = db.Column(db.DateTime, default=db.func.now())

    attendances = db.relationship("Attendance", backref="student", lazy=True)
    face_embeddings = db.relationship(
        "FaceEmbedding",
        backref="student",
        lazy=True,
        cascade="all, delete-orphan",
    )

    def to_dict(self):
        return {
            "student_id":  self.student_id,
            "name_en":     self.name_en,
            "name_kh":     self.name_kh,
            "year":        self.year,
            "section":     self.section,
            "contact":     self.contact,
            "picture_url": f"/api/students/{self.student_id}/photo" if self.picture else None,
        }

    def __repr__(self):
        return f"<Student {self.student_id} - {self.name_en}>"


class FaceEmbedding(db.Model):
    """Persistent copy of face embeddings; Redis is rebuilt from this table."""
    __tablename__ = "face_embeddings"

    key_suffix = db.Column(db.String(100), primary_key=True)  # e.g. TEE001:normal
    student_id = db.Column(
        db.String(50),
        db.ForeignKey("STUDENTS_info.student_id"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(100), nullable=False)
    variant = db.Column(db.String(30), default="normal", nullable=False)
    embedding = db.Column(db.LargeBinary, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())
    updated_at = db.Column(
        db.DateTime,
        default=db.func.now(),
        onupdate=db.func.now(),
    )

    def to_sync_dict(self):
        return {
            "key": self.key_suffix,
            "student_id": self.student_id,
            "name": self.name,
            "embedding": self.embedding,
        }

    def __repr__(self):
        return f"<FaceEmbedding {self.key_suffix}>"


class Room(db.Model):
    """IP camera room"""
    __tablename__ = "rooms"

    id        = db.Column(db.Integer, primary_key=True)
    room_name = db.Column(db.String(20), unique=True, nullable=False)   # "207"
    rtsp_url  = db.Column(db.String(255), nullable=False)               # "rtsp://192.168.1.x:554/stream"
    is_active = db.Column(db.Boolean, default=True)

    schedules = db.relationship("Schedule", backref="room", lazy=True)

    def to_dict(self):
        return {
            "id":        self.id,
            "room_name": self.room_name,
            "rtsp_url":  self.rtsp_url,
            "is_active": self.is_active,
        }

    def __repr__(self):
        return f"<Room {self.room_name}>"


class Subject(db.Model):
    """Course / subject"""
    __tablename__ = "subjects"

    id           = db.Column(db.Integer, primary_key=True)
    subject_code = db.Column(db.String(20), unique=True, nullable=False)  # "CS301"
    subject_name = db.Column(db.String(100), nullable=False)              # "Data Communication"

    schedules = db.relationship("Schedule", backref="subject", lazy=True)

    def to_dict(self):
        return {
            "id":           self.id,
            "subject_code": self.subject_code,
            "subject_name": self.subject_name,
        }

    def __repr__(self):
        return f"<Subject {self.subject_code} - {self.subject_name}>"


class Schedule(db.Model):
    """Class session: which room, which class, which subject, at what time"""
    __tablename__ = "schedules"

    id            = db.Column(db.Integer, primary_key=True)
    room_id       = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    subject_id    = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    lecturer_id   = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    year          = db.Column(db.Integer, nullable=False)        # 1, 2, 3, 4
    section       = db.Column(db.String(10), nullable=False)     # "A", "B", "C"
    day_of_week   = db.Column(db.String(10), nullable=False)     # "Monday"
    start_time    = db.Column(db.Time, nullable=False)           # 07:00
    end_time      = db.Column(db.Time, nullable=False)           # 09:00
    semester      = db.Column(db.Integer, default=1)
    academic_year = db.Column(db.String(20), default="2025-2026")

    attendances = db.relationship("Attendance", backref="schedule", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":            self.id,
            "room_id":       self.room_id,
            "room_name":     self.room.room_name if self.room else None,
            "subject_id":    self.subject_id,
            "subject_name":  self.subject.subject_name if self.subject else None,
            "subject_code":  self.subject.subject_code if self.subject else None,
            "lecturer_id":   self.lecturer_id,
            "year":          self.year,
            "section":       self.section,
            "day_of_week":   self.day_of_week,
            "start_time":    str(self.start_time),
            "end_time":      str(self.end_time),
            "semester":      self.semester,
            "academic_year": self.academic_year,
        }

    def __repr__(self):
        return f"<Schedule Year{self.year}{self.section} {self.day_of_week} {self.start_time}-{self.end_time}>"


class ExtraSession(db.Model):
    """One-time extra or override class on a specific calendar date."""
    __tablename__ = "extra_sessions"

    id           = db.Column(db.Integer, primary_key=True)
    date         = db.Column(db.Date, nullable=False)
    room_id      = db.Column(db.Integer, db.ForeignKey("rooms.id"), nullable=False)
    subject_id   = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=True)
    year         = db.Column(db.Integer, nullable=True)
    section      = db.Column(db.String(10), nullable=True)
    start_time   = db.Column(db.Time, nullable=False)
    end_time     = db.Column(db.Time, nullable=False)
    note         = db.Column(db.String(255), nullable=True)
    created_by   = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at   = db.Column(db.DateTime, default=db.func.now())

    room    = db.relationship("Room",    foreign_keys=[room_id])
    subject = db.relationship("Subject", foreign_keys=[subject_id])

    def to_dict(self):
        return {
            "id":           self.id,
            "date":         str(self.date),
            "room_id":      self.room_id,
            "room_name":    self.room.room_name if self.room else None,
            "subject_id":   self.subject_id,
            "subject_name": self.subject.subject_name if self.subject else None,
            "subject_code": self.subject.subject_code if self.subject else None,
            "year":         self.year,
            "section":      self.section,
            "start_time":   str(self.start_time),
            "end_time":     str(self.end_time),
            "note":         self.note,
            "created_by":   self.created_by,
            "created_at":   str(self.created_at),
        }

    def __repr__(self):
        return f"<ExtraSession {self.date} room={self.room_id}>"


class Attendance(db.Model):
    """Attendance record per student per schedule session"""
    __tablename__ = "attendance"

    id            = db.Column(db.Integer, primary_key=True)
    schedule_id   = db.Column(db.Integer, db.ForeignKey("schedules.id", ondelete="CASCADE"), nullable=False)
    student_id    = db.Column(db.String(50), db.ForeignKey("STUDENTS_info.student_id"), nullable=False)
    check_in_time = db.Column(db.DateTime, default=db.func.now())
    status        = db.Column(db.String(20), default="present")  # present / late / absent

    def to_dict(self):
        return {
            "id":            self.id,
            "schedule_id":   self.schedule_id,
            "student_id":    self.student_id,
            "check_in_time": str(self.check_in_time),
            "status":        self.status,
        }

    def __repr__(self):
        return f"<Attendance {self.student_id} - {self.status}>"
