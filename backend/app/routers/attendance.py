import datetime
import io
import logging
import pickle
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db, SessionLocal
from app.models import (
    Teacher,
    Student,
    Subject,
    ClassHourSlot,
    AttendanceSession,
    AttendanceRecord,
    StudentSubject,
)
from app.schemas import (
    SessionCreate,
    SessionResponse,
    AttendanceRecordResponse,
    AttendanceRecordUpdate,
)
from app.services.auth_service import get_current_teacher, decode_access_token
from app.services import face_recognition_service as frs
from app.services.alerts import send_absentee_alert

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/attendance", tags=["Attendance"])

def _trigger_absentee_alerts(session_id: int, db: Session):
    session = db.query(AttendanceSession).options(joinedload(AttendanceSession.subject)).filter(AttendanceSession.id == session_id).first()
    if not session: return

    absent_records = db.query(AttendanceRecord).options(joinedload(AttendanceRecord.student)).filter(
        AttendanceRecord.session_id == session_id,
        AttendanceRecord.status == "absent"
    ).all()

    for record in absent_records:
        if record.student:
            send_absentee_alert(
                student_name=record.student.name,
                registration_number=record.student.registration_number,
                subject_name=session.subject.subject_name,
                session_date=str(session.session_date)
            )


# ─────────────────────────────────────────────
# Start Session
# ─────────────────────────────────────────────

@router.post("/sessions/start", response_model=dict)
def start_session(
    data: SessionCreate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Start a new attendance session for a subject + slot.

    Validates:
    - Subject belongs to teacher.
    - Slot belongs to teacher.
    - Current time is within the slot's time range (CS-07).
    - No other active session exists for this subject+slot+date.
    """
    subject = (
        db.query(Subject)
        .filter(Subject.id == data.subject_id, Subject.teacher_id == teacher.id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    slot = (
        db.query(ClassHourSlot)
        .filter(ClassHourSlot.id == data.slot_id, ClassHourSlot.teacher_id == teacher.id)
        .first()
    )
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    # Validate current time is within slot range
    now = datetime.datetime.now().time()
    if now < slot.start_time or now > slot.end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot start session outside slot time ({slot.start_time} - {slot.end_time}). Current time: {now.strftime('%H:%M')}",
        )

    # Prevent duplicate active sessions
    today = datetime.date.today()
    existing = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.subject_id == data.subject_id,
            AttendanceSession.slot_id == data.slot_id,
            AttendanceSession.session_date == today,
            AttendanceSession.is_active == 1,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An active session already exists for this subject and slot today",
        )

    enrolled_count = (
        db.query(StudentSubject.student_id)
        .filter(StudentSubject.subject_id == data.subject_id)
        .count()
    )
    if enrolled_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot start session: no students are enrolled in this subject",
        )

    session = AttendanceSession(
        subject_id=data.subject_id,
        slot_id=data.slot_id,
        teacher_id=teacher.id,
        session_date=today,
        start_time=datetime.datetime.now(),
        capture_window_seconds=settings.DEFAULT_CAPTURE_WINDOW_SECONDS,
        is_active=1,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Pre-create absent records for all enrolled students
    enrolled_ids = (
        db.query(StudentSubject.student_id)
        .filter(StudentSubject.subject_id == data.subject_id)
        .all()
    )
    for (sid,) in enrolled_ids:
        record = AttendanceRecord(
            session_id=session.id,
            student_id=sid,
            status="absent",
        )
        db.add(record)
    db.commit()

    return {
        "success": True,
        "data": SessionResponse.model_validate(session).model_dump(),
    }


# ─────────────────────────────────────────────
# Stop Session
# ─────────────────────────────────────────────

@router.post("/sessions/{session_id}/stop", response_model=dict)
def stop_session(
    session_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Manually stop an active session."""
    session = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.id == session_id,
            AttendanceSession.teacher_id == teacher.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.is_active == 0:
        raise HTTPException(status_code=400, detail="Session is already stopped")

    session.is_active = 0
    session.end_time = datetime.datetime.now()
    db.commit()
    db.refresh(session)
    
    _trigger_absentee_alerts(session.id, db)

    return {
        "success": True,
        "data": SessionResponse.model_validate(session).model_dump(),
    }


# ─────────────────────────────────────────────
# List Sessions
# ─────────────────────────────────────────────

@router.get("/sessions", response_model=dict)
def list_sessions(
    subject_id: Optional[int] = Query(None),
    date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """List attendance sessions, optionally filtered by subject and date."""
    query = db.query(AttendanceSession).filter(
        AttendanceSession.teacher_id == teacher.id
    )
    if subject_id:
        query = query.filter(AttendanceSession.subject_id == subject_id)
    if date:
        try:
            filter_date = datetime.date.fromisoformat(date)
            query = query.filter(AttendanceSession.session_date == filter_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    sessions = query.order_by(AttendanceSession.start_time.desc()).all()
    result = [SessionResponse.model_validate(s).model_dump() for s in sessions]
    return {"success": True, "data": result}


# ─────────────────────────────────────────────
# Session Records
# ─────────────────────────────────────────────

@router.get("/sessions/{session_id}/records", response_model=dict)
def get_session_records(
    session_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Get all attendance records for a session."""
    session = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.id == session_id,
            AttendanceSession.teacher_id == teacher.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    records = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.session_id == session_id)
        .options(joinedload(AttendanceRecord.student))
        .all()
    )
    result = [
        AttendanceRecordResponse(
            id=r.id,
            session_id=r.session_id,
            student_id=r.student_id,
            student_name=r.student.name if r.student else None,
            registration_number=r.student.registration_number if r.student else None,
            status=r.status,
            confidence=r.confidence,
            recognized_at=r.recognized_at,
        ).model_dump()
        for r in records
    ]
    return {"success": True, "data": result}


# ─────────────────────────────────────────────
# Manual Override
# ─────────────────────────────────────────────

@router.put("/records/{record_id}", response_model=dict)
def update_record(
    record_id: int,
    data: AttendanceRecordUpdate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Manually override a student's attendance status (present/absent)."""
    record = (
        db.query(AttendanceRecord)
        .join(AttendanceSession)
        .filter(
            AttendanceRecord.id == record_id,
            AttendanceSession.teacher_id == teacher.id,
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    record.status = data.status
    if data.status == "present" and record.recognized_at is None:
        record.recognized_at = datetime.datetime.now()
    db.commit()
    db.refresh(record)

    return {"success": True, "message": f"Record updated to {data.status}"}


# ─────────────────────────────────────────────
# Excel Export
# ─────────────────────────────────────────────

@router.get("/export", response_model=None)
def export_attendance(
    request: Request,
    subject_id: int = Query(...),
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    """Export attendance records as an Excel (.xlsx) file.

    Columns: Student Name, Registration Number, Date, Class Hour Slot,
    Session Time, Subject, Status.
    """
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        raise HTTPException(status_code=401, detail='Missing or invalid authorization header')

    token = auth_header.split(' ', 1)[1]
    try:
        token_data = decode_access_token(token)
        if token_data.role not in ("teacher", "admin"):
            raise HTTPException(status_code=403, detail="Not enough permissions")
        teacher_id = token_data.user_id
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid auth token")

    try:
        sd = datetime.date.fromisoformat(start_date)
        ed = datetime.date.fromisoformat(end_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.teacher_id == teacher_id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    sessions = (
        db.query(AttendanceSession)
        .filter(
            AttendanceSession.subject_id == subject_id,
            AttendanceSession.teacher_id == teacher_id,
            AttendanceSession.session_date >= sd,
            AttendanceSession.session_date <= ed,
        )
        .all()
    )

    rows = []
    for sess in sessions:
        slot = db.query(ClassHourSlot).filter(ClassHourSlot.id == sess.slot_id).first()
        records = (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.session_id == sess.id)
            .options(joinedload(AttendanceRecord.student))
            .all()
        )
        for r in records:
            rows.append({
                "Student Name": r.student.name if r.student else "Unknown",
                "Registration Number": r.student.registration_number if r.student else "N/A",
                "Date": sess.session_date.isoformat(),
                "Class Hour Slot": slot.slot_name if slot else "N/A",
                "Session Time": sess.start_time.strftime("%H:%M") if sess.start_time else "N/A",
                "Subject": subject.subject_name,
                "Status": r.status.capitalize(),
            })

    df = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Attendance")
    output.seek(0)

    filename = f"attendance_{subject.subject_code}_{start_date}_to_{end_date}.xlsx"

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ─────────────────────────────────────────────
# WebSocket — Live Face Recognition
# ─────────────────────────────────────────────

@router.websocket("/ws/{session_id}")
async def live_recognition(websocket: WebSocket, session_id: int):
    """WebSocket endpoint for real-time face recognition during a session.

    The frontend captures webcam frames, sends them as binary (JPEG bytes).
    This endpoint:
    1. Decodes the frame.
    2. Runs face detection + matching.
    3. Returns JSON with recognized students and bounding boxes.
    4. Marks matched students as present in the database.
    """
    await websocket.accept()

    # Authenticate via query param token
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008, reason="Missing auth token")
        return

    try:
        token_data = decode_access_token(token)
    except Exception:
        await websocket.close(code=1008, reason="Invalid auth token")
        return

    db = SessionLocal()
    try:
        # Validate session
        session = (
            db.query(AttendanceSession)
            .filter(
                AttendanceSession.id == session_id,
                AttendanceSession.teacher_id == token_data.user_id,
                AttendanceSession.is_active == 1,
            )
            .first()
        )
        if not session:
            await websocket.close(code=1008, reason="Session not found or inactive")
            return

        # Load known encodings for enrolled students
        enrolled_students = (
            db.query(Student)
            .join(StudentSubject)
            .filter(StudentSubject.subject_id == session.subject_id)
            .all()
        )

        known_encodings = []
        known_ids = []
        for student in enrolled_students:
            if student.face_encodings:
                for enc_list in student.face_encodings:
                    try:
                        enc = np.array(enc_list)
                        known_encodings.append(enc)
                        known_ids.append(student.id)
                    except Exception:
                        continue

        # Track already-marked students to avoid duplicates (FR-07)
        marked_ids = set()
        existing_present = (
            db.query(AttendanceRecord.student_id)
            .filter(
                AttendanceRecord.session_id == session_id,
                AttendanceRecord.status == "present",
            )
            .all()
        )
        for (sid,) in existing_present:
            marked_ids.add(sid)

        # Send ready signal
        await websocket.send_json({
            "type": "ready",
            "enrolled_count": len(enrolled_students),
            "encodings_loaded": len(known_encodings),
        })
        
        logger.info(f"Session {session_id} started: {len(enrolled_students)} enrolled, {len(known_encodings)} encodings loaded for matching")

        import cv2

        while True:
            try:
                # Receive JPEG bytes from the frontend
                frame_bytes = await websocket.receive_bytes()

                # Decode JPEG to numpy array
                nparr = np.frombuffer(frame_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                if frame is None:
                    await websocket.send_json({"type": "error", "message": "Invalid frame"})
                    continue

                # Resize frame for consistent processing (faster and better detection)
                frame_height, frame_width = frame.shape[:2]
                if frame_height > 480 or frame_width > 640:
                    frame = cv2.resize(frame, (640, 480), interpolation=cv2.INTER_LINEAR)

                # Convert BGR to RGB for FaceNet
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                # Run face matching
                results = frs.match_faces(frame_rgb, known_encodings, known_ids)

                response_faces = []
                for result in results:
                    top, right, bottom, left = result["location"]
                    face_data = {
                        "location": {"top": top, "right": right, "bottom": bottom, "left": left},
                        "confidence": result["confidence"],
                        "student_id": result["student_id"],
                        "student_name": None,
                        "status": "unknown",
                    }

                    if result["student_id"] is not None:
                        # Find student name
                        student = db.query(Student).filter(Student.id == result["student_id"]).first()
                        if student:
                            face_data["student_name"] = student.name
                            face_data["registration_number"] = student.registration_number

                        if result["confidence"] >= settings.CONFIDENCE_THRESHOLD:
                            face_data["status"] = "recognized"

                            # Mark present if not already marked
                            if result["student_id"] not in marked_ids:
                                record = (
                                    db.query(AttendanceRecord)
                                    .filter(
                                        AttendanceRecord.session_id == session_id,
                                        AttendanceRecord.student_id == result["student_id"],
                                    )
                                    .first()
                                )
                                if record:
                                    record.status = "present"
                                    record.confidence = result["confidence"]
                                    record.recognized_at = datetime.datetime.now()
                                    db.commit()
                                    marked_ids.add(result["student_id"])
                                    face_data["newly_marked"] = True
                        else:
                            face_data["status"] = "low_confidence"
                    else:
                        face_data["status"] = "unknown"

                    response_faces.append(face_data)

                # Check if session should auto-stop
                elapsed = (datetime.datetime.now() - session.start_time).total_seconds()
                should_stop = elapsed >= session.capture_window_seconds

                await websocket.send_json({
                    "type": "frame_result",
                    "faces": response_faces,
                    "marked_count": len(marked_ids),
                    "total_enrolled": len(enrolled_students),
                    "elapsed_seconds": round(elapsed, 1),
                    "should_stop": should_stop,
                })

                if should_stop:
                    session.is_active = 0
                    session.end_time = datetime.datetime.now()
                    db.commit()
                    _trigger_absentee_alerts(session.id, db)
                    await websocket.send_json({"type": "session_ended", "reason": "capture_window_elapsed"})
                    break

            except WebSocketDisconnect:
                break

    finally:
        db.close()
