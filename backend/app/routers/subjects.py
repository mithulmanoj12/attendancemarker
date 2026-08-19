"""Subjects router — CRUD operations for subjects (teacher-only)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Teacher, Subject, Student, StudentSubject, AttendanceSession, AttendanceRecord
from app.schemas import SubjectCreate, SubjectResponse
from app.services.auth_service import get_current_teacher

router = APIRouter(prefix="/api/subjects", tags=["Subjects"])


def _serialize_subject(subject: Subject) -> dict:
    return SubjectResponse.model_validate({
        "id": subject.id,
        "subject_code": subject.subject_code,
        "subject_name": subject.subject_name,
        "teacher_id": subject.teacher_id,
        "enrollment_count": len(subject.students) if subject.students else 0,
    }).model_dump()


@router.post("/", response_model=dict)
def create_subject(
    data: SubjectCreate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Create a new subject."""
    existing = db.query(Subject).filter(Subject.subject_code == data.subject_code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subject code already exists",
        )

    subject = Subject(
        subject_code=data.subject_code,
        subject_name=data.subject_name,
        teacher_id=teacher.id,
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)

    return {
        "success": True,
        "data": _serialize_subject(subject),
    }


@router.get("/", response_model=dict)
def list_subjects(
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """List all subjects for the current teacher."""
    subjects = (
        db.query(Subject)
        .filter(Subject.teacher_id == teacher.id)
        .order_by(Subject.subject_name)
        .all()
    )
    result = [_serialize_subject(s) for s in subjects]
    return {"success": True, "data": result}


@router.get("/{subject_id}", response_model=dict)
def get_subject(
    subject_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Get a specific subject."""
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.teacher_id == teacher.id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    return {"success": True, "data": _serialize_subject(subject)}


@router.put("/{subject_id}", response_model=dict)
def update_subject(
    subject_id: int,
    data: SubjectCreate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Update a subject."""
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.teacher_id == teacher.id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    # Check code uniqueness (excluding current subject)
    dup = (
        db.query(Subject)
        .filter(Subject.subject_code == data.subject_code, Subject.id != subject_id)
        .first()
    )
    if dup:
        raise HTTPException(status_code=400, detail="Subject code already exists")

    subject.subject_code = data.subject_code
    subject.subject_name = data.subject_name
    db.commit()
    db.refresh(subject)

    return {"success": True, "data": _serialize_subject(subject)}


@router.delete("/{subject_id}", response_model=dict)
def delete_subject(
    subject_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Delete a subject."""
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.teacher_id == teacher.id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    active_sessions = (
        db.query(AttendanceSession)
        .filter(AttendanceSession.subject_id == subject_id, AttendanceSession.is_active == 1)
        .count()
    )
    if active_sessions > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete subject while active attendance sessions exist for it.",
        )

    session_ids = [sid for (sid,) in db.query(AttendanceSession.id).filter(AttendanceSession.subject_id == subject_id).all()]
    if session_ids:
        db.query(AttendanceRecord).filter(AttendanceRecord.session_id.in_(session_ids)).delete(synchronize_session=False)
        db.query(AttendanceSession).filter(AttendanceSession.id.in_(session_ids)).delete(synchronize_session=False)

    db.query(StudentSubject).filter(StudentSubject.subject_id == subject_id).delete(synchronize_session=False)
    db.delete(subject)
    db.commit()
    return {"success": True, "message": "Subject deleted"}


# ─────────────────────────────────────────────
# Enroll / unenroll students in a subject
# ─────────────────────────────────────────────

@router.post("/{subject_id}/enroll/{student_id}", response_model=dict)
def enroll_student(
    subject_id: int,
    student_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Enroll a student in a subject."""
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.teacher_id == teacher.id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    existing = (
        db.query(StudentSubject)
        .filter(
            StudentSubject.student_id == student_id,
            StudentSubject.subject_id == subject_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Student already enrolled")

    enrollment = StudentSubject(student_id=student_id, subject_id=subject_id)
    db.add(enrollment)
    db.commit()
    return {"success": True, "message": f"Student {student.name} enrolled in {subject.subject_name}"}


@router.get("/{subject_id}/students", response_model=dict)
def list_enrolled_students(
    subject_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """List all students enrolled in a subject."""
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.teacher_id == teacher.id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    students = subject.students
    result = [
        {
            "id": s.id,
            "registration_number": s.registration_number,
            "name": s.name,
            "email": s.email,
            "encoding_count": len(s.face_encodings) if s.face_encodings else 0,
        }
        for s in students
    ]
    return {"success": True, "data": result}
