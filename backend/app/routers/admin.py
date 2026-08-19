"""Admin router — managing teachers and students."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import Teacher, Student
from app.schemas import (
    TeacherCreate,
    TeacherResponse,
    StudentCreate,
    StudentResponse,
)
from app.services.auth_service import get_current_admin, hash_password

router = APIRouter(prefix="/api/admin", tags=["Admin"])


# ─────────────────────────────────────────────
# Teachers Management
# ─────────────────────────────────────────────

@router.get("/teachers", response_model=dict)
def list_teachers(
    admin: Teacher = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List all teachers."""
    teachers = db.query(Teacher).all()
    result = [TeacherResponse.model_validate(t).model_dump() for t in teachers]
    return {"success": True, "data": result}


@router.post("/teachers", response_model=dict)
def create_teacher(
    data: TeacherCreate,
    admin: Teacher = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Create a new teacher account."""
    existing = db.query(Teacher).filter(Teacher.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    teacher = Teacher(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
    )
    db.add(teacher)
    db.commit()
    db.refresh(teacher)

    return {
        "success": True,
        "data": TeacherResponse.model_validate(teacher).model_dump(),
    }


@router.delete("/teachers/{teacher_id}", response_model=dict)
def delete_teacher(
    teacher_id: int,
    admin: Teacher = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Delete a teacher and their related data."""
    if admin.id == teacher_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin cannot delete themselves",
        )
        
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")

    db.delete(teacher)
    db.commit()
    return {"success": True, "message": "Teacher deleted successfully"}


# ─────────────────────────────────────────────
# Students Management
# ─────────────────────────────────────────────

@router.get("/students", response_model=dict)
def list_students(
    admin: Teacher = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List all students (Admin)."""
    students = db.query(Student).all()
    result = []
    for student in students:
        s_dict = StudentResponse.model_validate(student).model_dump()
        s_dict["encoding_count"] = len(student.face_encodings) if student.face_encodings else 0
        result.append(s_dict)
    return {"success": True, "data": result}

@router.delete("/students/{student_id}", response_model=dict)
def delete_student(
    student_id: int,
    admin: Teacher = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Delete a student and their data."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    db.delete(student)
    db.commit()
    return {"success": True, "message": "Student deleted successfully"}
