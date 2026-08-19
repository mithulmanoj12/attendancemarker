"""Authentication utilities — JWT token creation, password hashing, and dependency injection."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Teacher, Student
from app.schemas import TokenData

import bcrypt

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a plaintext password against a bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


# ─────────────────────────────────────────────
# JWT token
# ─────────────────────────────────────────────

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def create_access_token(
    user_id: int, role: str, expires_delta: Optional[timedelta] = None
) -> str:
    """Create a signed JWT access token."""
    to_encode = {"sub": str(user_id), "role": role}
    expire = datetime.now(timezone.utc) + (
        expires_delta
        or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> TokenData:
    """Decode and validate a JWT token, returning the embedded claims."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject",
            )
        return TokenData(user_id=int(user_id), role=role)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )


# ─────────────────────────────────────────────
# FastAPI dependencies
# ─────────────────────────────────────────────

def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> Teacher | Student:
    """Dependency that returns the currently authenticated user (teacher or student)."""
    token_data = decode_access_token(token)

    if token_data.role == "teacher" or token_data.role == "admin":
        user = db.query(Teacher).filter(Teacher.id == token_data.user_id).first()
    elif token_data.role == "student":
        user = db.query(Student).filter(Student.id == token_data.user_id).first()
    else:
        user = None

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    # Attach role info so downstream code can check it
    user._role = token_data.role  # type: ignore[attr-defined]
    return user


def get_current_teacher(
    current_user: Teacher | Student = Depends(get_current_user),
) -> Teacher:
    """Dependency that requires the authenticated user to be a teacher."""
    if not isinstance(current_user, Teacher):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher access required",
        )
    return current_user

def get_current_admin(
    current_user: Teacher = Depends(get_current_user),
) -> Teacher:
    """Dependency that requires the authenticated user to be an admin."""
    if not isinstance(current_user, Teacher) or not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


def get_current_student(
    current_user: Teacher | Student = Depends(get_current_user),
) -> Student:
    """Dependency that requires the authenticated user to be a student."""
    if not isinstance(current_user, Student):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student access required",
        )
    return current_user
