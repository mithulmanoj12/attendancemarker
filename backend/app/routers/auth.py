"""Authentication router — login and registration for teachers and students."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Teacher, Student
from app.schemas import (
    TeacherCreate,
    TeacherResponse,
    StudentCreate,
    StudentResponse,
    LoginRequest,
    Token,
)
from app.services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# ─────────────────────────────────────────────
# Teacher Registration
# ─────────────────────────────────────────────

@router.post("/teacher/register", response_model=dict)
def register_teacher(data: TeacherCreate, db: Session = Depends(get_db)):
    """Register a new teacher account."""
    # Check if email already exists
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


# ─────────────────────────────────────────────
# Login (Teachers Only)
# ─────────────────────────────────────────────

@router.post("/login", response_model=dict)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a teacher and return a JWT token."""
    teacher = db.query(Teacher).filter(Teacher.email == data.email).first()
    if teacher and verify_password(data.password, teacher.password_hash):
        role = "admin" if teacher.is_admin else "teacher"
        token = create_access_token(user_id=teacher.id, role=role)
        return {
            "success": True,
            "data": {
                "access_token": token,
                "token_type": "bearer",
                "role": role,
                "user": TeacherResponse.model_validate(teacher).model_dump(),
            },
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password",
    )
