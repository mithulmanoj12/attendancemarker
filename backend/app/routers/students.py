"""Students router — teacher-managed student enrollment, face capture, and dataset management."""

import json
import time
import asyncio
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from fastapi import BackgroundTasks

from app.database import get_db
from app.models import Student, Teacher
from app.schemas import StudentResponse, StudentCreate, CaptureStartRequest
from app.services.auth_service import get_current_teacher
from app.services.dataset import (
    run_initial_capture, 
    stop_capture, 
    get_capture_state,
    run_extended_capture,
    stop_extended_capture,
    get_extended_capture_state,
    active_frames
)

router = APIRouter(prefix="/api/students", tags=["Students"])


# ─────────────────────────────────────────────
# Create & List Students
# ─────────────────────────────────────────────

@router.post("/", response_model=dict)
def create_student(
    data: StudentCreate,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Register a new student account (Teacher only)."""
    existing_email = db.query(Student).filter(Student.email == data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    existing_reg = (
        db.query(Student)
        .filter(Student.registration_number == data.registration_number)
        .first()
    )
    if existing_reg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration number already exists",
        )

    student = Student(
        registration_number=data.registration_number,
        name=data.name,
        email=data.email,
        face_encodings=[]
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    if data.subject_ids:
        from app.models import StudentSubject
        for subj_id in data.subject_ids:
            student_subject = StudentSubject(student_id=student.id, subject_id=subj_id)
            db.add(student_subject)
        db.commit()

    response = StudentResponse(
        id=student.id,
        registration_number=student.registration_number,
        name=student.name,
        email=student.email,
        encoding_count=0,
        created_at=student.created_at,
    )

    return {"success": True, "data": response.model_dump()}

@router.get("/", response_model=dict)
def get_all_students(
    current_teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Get all enrolled students (Teacher only)."""
    students = db.query(Student).all()
    results = []
    for s in students:
        enc_count = len(s.face_encodings) if s.face_encodings else 0
        results.append(StudentResponse(
            id=s.id,
            registration_number=s.registration_number,
            name=s.name,
            email=s.email,
            encoding_count=enc_count,
            created_at=s.created_at,
        ).model_dump())
    
    return {"success": True, "data": results}


# ─────────────────────────────────────────────
# Initial 50-Frame Registration Capture
# ─────────────────────────────────────────────

@router.post("/{student_id}/capture/start")
def start_capture(
    student_id: int,
    request: CaptureStartRequest,
    background_tasks: BackgroundTasks,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    """Begin 50-frame registration capture for a student."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    background_tasks.add_task(run_initial_capture, student_id, request.camera_source)
    return {"success": True, "message": "Capture started"}

@router.post("/{student_id}/capture/stop")
def stop_capture_route(
    student_id: int,
    current_teacher: Teacher = Depends(get_current_teacher),
):
    """Abort an in-progress registration capture."""
    stop_capture(student_id)
    return {"success": True, "message": "Capture stop requested"}

@router.get("/{student_id}/capture/stream")
async def capture_stream(
    student_id: int,
    # Cannot easily use Depends with SSE without passing tokens in query string, 
    # for simplicity in this demo we skip strict auth on the SSE stream or assume it's protected at a higher level.
):
    """SSE stream emitting valid frame count during initial registration."""
    async def event_generator():
        while True:
            state = get_capture_state(student_id)
            yield f"data: {json.dumps(state)}\n\n"
            if state["status"] in ["completed", "stopped", "timeout", "error", "aborted", "idle"]:
                break
            await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.get("/{student_id}/capture/video")
def capture_video_stream(student_id: int):
    """MJPEG stream for live camera feed during registration."""
    def generate_frames():
        while True:
            frame = active_frames.get(student_id)
            if frame:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            else:
                time.sleep(0.1)
                
            # Stop streaming if both captures are inactive
            state = get_capture_state(student_id)
            ext_state = get_extended_capture_state(student_id)
            
            if state["status"] not in ["running"] and ext_state["status"] not in ["running"]:
                break
                
            time.sleep(0.05)

    return StreamingResponse(generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")


# ─────────────────────────────────────────────
# Extended 10-Minute Data Session
# ─────────────────────────────────────────────

@router.post("/{student_id}/add-data/start")
def start_extended_capture(
    student_id: int,
    request: CaptureStartRequest,
    background_tasks: BackgroundTasks,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    """Begin extended 10-minute data recording session."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    background_tasks.add_task(run_extended_capture, student_id, request.camera_source)
    return {"success": True, "message": "Extended capture started"}

@router.post("/{student_id}/add-data/stop")
def stop_extended_capture_route(
    student_id: int,
    current_teacher: Teacher = Depends(get_current_teacher),
):
    """Stop extended session early and save collected encodings."""
    stop_extended_capture(student_id)
    return {"success": True, "message": "Extended capture stop requested"}

@router.delete("/{student_id}", response_model=dict)
def delete_student(
    student_id: int,
    current_teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Delete a student, their enrollments, and all attendance records (Teacher only)."""
    from app.models import AttendanceRecord, StudentSubject

    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    try:
        # 1. Remove attendance records (FK student_id has no CASCADE in DB)
        db.query(AttendanceRecord).filter(AttendanceRecord.student_id == student_id).delete(synchronize_session=False)

        # 2. Remove subject enrollments (FK has CASCADE but be explicit)
        db.query(StudentSubject).filter(StudentSubject.student_id == student_id).delete(synchronize_session=False)

        # 3. Delete the student row
        db.delete(student)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete student: {str(exc)}",
        )

    return {"success": True, "message": "Student deleted successfully"}


@router.get("/{student_id}/add-data/stream")
async def extended_capture_stream(
    student_id: int,
):
    """SSE stream emitting progress during extended recording session."""
    async def event_generator():
        while True:
            state = get_extended_capture_state(student_id)
            yield f"data: {json.dumps(state)}\n\n"
            if state["status"] in ["completed", "stopped", "error", "idle"]:
                break
            await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/{student_id}/debug/encodings")
def get_student_encodings_debug(
    student_id: int,
    db: Session = Depends(get_db),
):
    """DEBUG endpoint: Get encoding count and sample info for a student."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    encoding_count = len(student.face_encodings) if student.face_encodings else 0
    
    # Validate encoding format
    valid_encodings = 0
    if student.face_encodings:
        for enc in student.face_encodings:
            try:
                enc_array = np.array(enc)
                if enc_array.shape == (512,):  # FaceNet uses 512-d embeddings
                    valid_encodings += 1
                else:
                    import logging
                    logging.warning(f"Student {student_id} has invalid encoding shape: {enc_array.shape}")
            except Exception as e:
                import logging
                logging.error(f"Error validating encoding for student {student_id}: {e}")

    return {
        "success": True,
        "student_id": student.id,
        "student_name": student.name,
        "registration_number": student.registration_number,
        "total_encodings": encoding_count,
        "valid_encodings": valid_encodings,
        "encodings_ready": valid_encodings >= 10,
        "message": f"Student has {valid_encodings} valid encodings (need >=10 for recognition)" if valid_encodings > 0 else "No encodings. Student needs initial registration.",
    }

