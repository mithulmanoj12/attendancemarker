"""Pydantic schemas for request/response validation."""

import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# ─────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[str] = None  # "teacher" or "student"


# ─────────────────────────────────────────────
# Teacher
# ─────────────────────────────────────────────

class TeacherCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(..., min_length=6)


class TeacherResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime.datetime

    model_config = {"from_attributes": True}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ─────────────────────────────────────────────
# Student
# ─────────────────────────────────────────────

class StudentCreate(BaseModel):
    registration_number: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    subject_ids: list[int] = []


class StudentResponse(BaseModel):
    id: int
    registration_number: str
    name: str
    email: str
    encoding_count: int = 0
    created_at: datetime.datetime

    model_config = {"from_attributes": True}

class CaptureStartRequest(BaseModel):
    camera_source: str = "0"  # "0" for webcam, or "http://..." for IP camera


# ─────────────────────────────────────────────
# Subject
# ─────────────────────────────────────────────

class SubjectCreate(BaseModel):
    subject_code: str = Field(..., min_length=1, max_length=20)
    subject_name: str = Field(..., min_length=2, max_length=255)


class SubjectResponse(BaseModel):
    id: int
    subject_code: str
    subject_name: str
    teacher_id: int
    enrollment_count: int = 0

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Class Hour Slot
# ─────────────────────────────────────────────

class SlotCreate(BaseModel):
    slot_name: str = Field(..., min_length=1, max_length=100)
    start_time: str  # "HH:MM" format
    end_time: str    # "HH:MM" format


class SlotResponse(BaseModel):
    id: int
    slot_name: str
    start_time: datetime.time
    end_time: datetime.time
    teacher_id: int

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Attendance Session
# ─────────────────────────────────────────────

class SessionCreate(BaseModel):
    subject_id: int
    slot_id: int


class SessionResponse(BaseModel):
    id: int
    subject_id: int
    slot_id: int
    teacher_id: int
    session_date: datetime.date
    start_time: datetime.datetime
    end_time: Optional[datetime.datetime] = None
    capture_window_seconds: int
    is_active: int

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Attendance Record
# ─────────────────────────────────────────────

class AttendanceRecordResponse(BaseModel):
    id: int
    session_id: int
    student_id: int
    student_name: Optional[str] = None
    registration_number: Optional[str] = None
    status: str
    confidence: Optional[float] = None
    recognized_at: Optional[datetime.datetime] = None

    model_config = {"from_attributes": True}


class AttendanceRecordUpdate(BaseModel):
    status: str = Field(..., pattern="^(present|absent)$")


# ─────────────────────────────────────────────
# Settings
# ─────────────────────────────────────────────

class SettingUpdate(BaseModel):
    capture_window_seconds: Optional[int] = Field(None, ge=30, le=600)
    confidence_threshold: Optional[float] = Field(None, ge=0.5, le=0.95)

class SettingResponse(BaseModel):
    teacher_id: int
    capture_window_seconds: int
    confidence_threshold: float

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Generic API Response Wrapper
# ─────────────────────────────────────────────

class APIResponse(BaseModel):
    success: bool = True
    data: Optional[dict | list] = None
    message: Optional[str] = None
