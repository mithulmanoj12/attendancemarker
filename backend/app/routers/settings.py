# pyrefly: ignore [missing-import]
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Teacher, Setting
from app.schemas import SettingResponse, SettingUpdate
from app.services.auth_service import get_current_teacher

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("/", response_model=dict)
@router.get("", response_model=dict, include_in_schema=False)
def get_settings(
    db: Session = Depends(get_db),
    current_teacher: Teacher = Depends(get_current_teacher)
):
    """Get the current teacher's settings."""
    setting = db.query(Setting).filter(Setting.teacher_id == current_teacher.id).first()
    if not setting:
        setting = Setting(teacher_id=current_teacher.id)
        db.add(setting)
        db.commit()
        db.refresh(setting)
    
    return {
        "success": True,
        "data": SettingResponse.model_validate(setting).model_dump()
    }


@router.patch("/", response_model=dict)
@router.patch("", response_model=dict, include_in_schema=False)
def update_settings(
    data: SettingUpdate,
    db: Session = Depends(get_db),
    current_teacher: Teacher = Depends(get_current_teacher)
):
    """Update the current teacher's settings."""
    setting = db.query(Setting).filter(Setting.teacher_id == current_teacher.id).first()
    if not setting:
        setting = Setting(teacher_id=current_teacher.id)
        db.add(setting)
    
    if data.capture_window_seconds is not None:
        setting.capture_window_seconds = data.capture_window_seconds
    if data.confidence_threshold is not None:
        setting.confidence_threshold = data.confidence_threshold
        
    db.commit()
    db.refresh(setting)
    
    return {
        "success": True,
        "data": SettingResponse.model_validate(setting).model_dump()
    }
