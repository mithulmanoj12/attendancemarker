"""Class hour slots router — CRUD for time slots (teacher-only)."""

import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Teacher, ClassHourSlot, AttendanceSession, AttendanceRecord
from app.schemas import SlotCreate, SlotResponse
from app.services.auth_service import get_current_teacher

router = APIRouter(prefix="/api/slots", tags=["Class Hour Slots"])


def _parse_time(time_str: str) -> datetime.time:
    """Parse a HH:MM string to a time object."""
    try:
        return datetime.datetime.strptime(time_str, "%H:%M").time()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid time format: '{time_str}'. Use HH:MM (e.g. 09:00).",
        )


@router.post("/", response_model=dict)
def create_slot(
    data: SlotCreate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Create a new class hour slot."""
    start = _parse_time(data.start_time)
    end = _parse_time(data.end_time)

    if start >= end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start time must be before end time",
        )

    slot = ClassHourSlot(
        slot_name=data.slot_name,
        start_time=start,
        end_time=end,
        teacher_id=teacher.id,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)

    return {
        "success": True,
        "data": SlotResponse.model_validate(slot).model_dump(),
    }


@router.get("/", response_model=dict)
def list_slots(
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """List all class hour slots for the current teacher."""
    slots = (
        db.query(ClassHourSlot)
        .filter(ClassHourSlot.teacher_id == teacher.id)
        .order_by(ClassHourSlot.start_time)
        .all()
    )
    result = [SlotResponse.model_validate(s).model_dump() for s in slots]
    return {"success": True, "data": result}


@router.put("/{slot_id}", response_model=dict)
def update_slot(
    slot_id: int,
    data: SlotCreate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Update a class hour slot."""
    slot = (
        db.query(ClassHourSlot)
        .filter(ClassHourSlot.id == slot_id, ClassHourSlot.teacher_id == teacher.id)
        .first()
    )
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    start = _parse_time(data.start_time)
    end = _parse_time(data.end_time)
    if start >= end:
        raise HTTPException(status_code=400, detail="Start time must be before end time")

    slot.slot_name = data.slot_name
    slot.start_time = start
    slot.end_time = end
    db.commit()
    db.refresh(slot)

    return {
        "success": True,
        "data": SlotResponse.model_validate(slot).model_dump(),
    }


@router.delete("/{slot_id}", response_model=dict)
def delete_slot(
    slot_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    """Delete a class hour slot."""
    slot = (
        db.query(ClassHourSlot)
        .filter(ClassHourSlot.id == slot_id, ClassHourSlot.teacher_id == teacher.id)
        .first()
    )
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    active_sessions = (
        db.query(AttendanceSession)
        .filter(AttendanceSession.slot_id == slot_id, AttendanceSession.is_active == 1)
        .count()
    )
    if active_sessions > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete slot while active attendance sessions exist for it.",
        )

    session_ids = [sid for (sid,) in db.query(AttendanceSession.id).filter(AttendanceSession.slot_id == slot_id).all()]
    if session_ids:
        db.query(AttendanceRecord).filter(AttendanceRecord.session_id.in_(session_ids)).delete(synchronize_session=False)
        db.query(AttendanceSession).filter(AttendanceSession.id.in_(session_ids)).delete(synchronize_session=False)

    db.delete(slot)
    db.commit()
    return {"success": True, "message": "Slot deleted"}
