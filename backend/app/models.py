import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    Time,
    Float,
    ForeignKey,
    JSON,
    Text,
    Enum as SAEnum,
    LargeBinary,
    Boolean,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Teacher(Base):
    """Teacher / Instructor who operates the attendance system."""

    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    subjects = relationship("Subject", back_populates="teacher")
    sessions = relationship("AttendanceSession", back_populates="teacher")
    settings = relationship("Setting", back_populates="teacher", uselist=False)

class Setting(Base):
    """Teacher-specific settings."""

    __tablename__ = "settings"

    teacher_id = Column(Integer, ForeignKey("teachers.id"), primary_key=True)
    capture_window_seconds = Column(Integer, default=90)
    confidence_threshold = Column(Float, default=0.70)

    # Relationships
    teacher = relationship("Teacher", back_populates="settings")


class Student(Base):
    """Student who registers for face-recognition-based attendance."""

    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    registration_number = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    face_encodings = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    attendance_records = relationship("AttendanceRecord", back_populates="student", cascade="all, delete-orphan")
    subjects = relationship("Subject", secondary="student_subjects", back_populates="students")


class Subject(Base):
    """A subject / course managed by a teacher."""

    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    subject_code = Column(String(20), unique=True, nullable=False)
    subject_name = Column(String(255), nullable=False)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)

    # Relationships
    teacher = relationship("Teacher", back_populates="subjects")
    sessions = relationship("AttendanceSession", back_populates="subject")
    students = relationship("Student", secondary="student_subjects", back_populates="subjects")

    @property
    def enrollment_count(self) -> int:
        return len(self.students) if self.students else 0


class StudentSubject(Base):
    """Association table linking students to subjects."""

    __tablename__ = "student_subjects"

    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), primary_key=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), primary_key=True)


class ClassHourSlot(Base):
    """A time slot for a class period (e.g., Period 1: 9:00–9:55 AM)."""

    __tablename__ = "class_hour_slots"

    id = Column(Integer, primary_key=True, index=True)
    slot_name = Column(String(100), nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)

    # Relationships
    sessions = relationship("AttendanceSession", back_populates="slot")


class AttendanceSession(Base):
    """A single attendance-taking session for a subject during a class slot."""

    __tablename__ = "attendance_sessions"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    slot_id = Column(Integer, ForeignKey("class_hour_slots.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    session_date = Column(Date, nullable=False, default=datetime.date.today)
    start_time = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    capture_window_seconds = Column(Integer, default=90)
    is_active = Column(Integer, default=1)  # 1 = active, 0 = completed

    # Relationships
    subject = relationship("Subject", back_populates="sessions")
    slot = relationship("ClassHourSlot", back_populates="sessions")
    teacher = relationship("Teacher", back_populates="sessions")
    records = relationship("AttendanceRecord", back_populates="session", cascade="all, delete-orphan")


class AttendanceRecord(Base):
    """Individual attendance record for a student in a session."""

    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("attendance_sessions.id", ondelete="CASCADE"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    status = Column(String(10), default="absent")  # "present" or "absent"
    confidence = Column(Float, nullable=True)  # Recognition confidence percentage
    recognized_at = Column(DateTime, nullable=True)  # When the face was recognized
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    session = relationship("AttendanceSession", back_populates="records")
    student = relationship("Student", back_populates="attendance_records")
