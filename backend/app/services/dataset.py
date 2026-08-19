"""Dataset capture background processes and state management."""

import time
import asyncio
import logging
import cv2
from app.database import SessionLocal
from app.models import Student
from app.services.camera import CameraSource
from app.utils.frame import validate_frame
import numpy as np

logger = logging.getLogger(__name__)

# State dictionaries to store progress of running captures
# Keys: student_id
# Values: dict with state info
active_captures = {}
active_extended_captures = {}

# Keys: student_id
# Values: bytes (latest jpeg encoded frame)
active_frames = {}

def get_capture_state(student_id: int):
    return active_captures.get(student_id, {"status": "idle", "count": 0, "total": 50, "message": ""})

def get_extended_capture_state(student_id: int):
    return active_extended_captures.get(student_id, {"status": "idle", "count": 0, "elapsed": 0, "message": ""})

def stop_capture(student_id: int):
    if student_id in active_captures:
        active_captures[student_id]["status"] = "stopped"

def stop_extended_capture(student_id: int):
    if student_id in active_extended_captures:
        active_extended_captures[student_id]["status"] = "stopped"

async def run_initial_capture(student_id: int, camera_source: str):
    """
    Captures 30 valid frames for initial registration (reduced from 50 for faster feedback).
    Times out after 120 seconds if 30 frames are not captured.
    """
    if student_id in active_captures and active_captures[student_id]["status"] == "running":
        return

    target_frames = 30  # Reduced from 50 for faster feedback
    active_captures[student_id] = {"status": "running", "count": 0, "total": target_frames, "message": "Initializing camera..."}
    
    db = SessionLocal()
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        active_captures[student_id] = {"status": "error", "message": "Student not found."}
        db.close()
        logger.error(f"Student {student_id} not found")
        return

    existing_encodings = []
    if student.face_encodings:
        existing_encodings = [np.array(enc) for enc in student.face_encodings]
        logger.info(f"Student {student_id} has {len(existing_encodings)} existing encodings")

    new_encodings = []
    cam = CameraSource(source=camera_source)
    if not cam.start():
        active_captures[student_id] = {"status": "error", "message": "Failed to open camera."}
        db.close()
        logger.error(f"Failed to open camera source: {camera_source}")
        return

    active_captures[student_id]["message"] = "Capturing..."
    logger.info(f"Starting initial capture for student {student_id}, target={target_frames} frames")
    
    start_time = time.time()
    max_duration = 120.0  # Reduced from 150
    frame_count = 0
    invalid_count = 0

    try:
        for frame in cam.get_frame(resize_to=(640, 480)):
            frame_count += 1
            
            # Save jpeg frame for streaming
            ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 50])
            if ret:
                active_frames[student_id] = buffer.tobytes()

            # Check for stop signal or timeout
            state = active_captures[student_id]["status"]
            if state == "stopped":
                logger.info(f"Capture stopped by user at {len(new_encodings)} frames")
                break
            
            elapsed = time.time() - start_time
            if elapsed > max_duration:
                active_captures[student_id]["status"] = "timeout"
                active_captures[student_id]["message"] = f"Timeout: Only {len(new_encodings)}/{target_frames} frames collected"
                logger.warning(f"Timeout for student {student_id}: {len(new_encodings)} frames in {elapsed:.1f}s")
                break

            if len(new_encodings) >= target_frames:
                break

            # Validate frame
            is_valid, reason, encoding = validate_frame(frame, existing_encodings + new_encodings)
            
            if is_valid:
                new_encodings.append(encoding)
                active_captures[student_id]["count"] = len(new_encodings)
                active_captures[student_id]["message"] = f"Valid frame {len(new_encodings)}/{target_frames}"
                logger.info(f"Student {student_id}: Valid frame {len(new_encodings)}/{target_frames}")
            else:
                invalid_count += 1
                active_captures[student_id]["message"] = f"Invalid: {reason} ({invalid_count} rejected)"
                if frame_count % 10 == 0:  # Log every 10 frames to avoid spam
                    logger.debug(f"Student {student_id} rejected frame {frame_count}: {reason}")

            # Async sleep to allow other tasks to run
            await asyncio.sleep(0.01)

        # Save to DB if we collected enough frames
        if len(new_encodings) >= target_frames:
            all_encodings = existing_encodings + new_encodings
            student.face_encodings = [enc.tolist() for enc in all_encodings]
            db.commit()
            active_captures[student_id]["status"] = "completed"
            active_captures[student_id]["message"] = f"Successfully captured {len(new_encodings)} frames."
            logger.info(f"Student {student_id} registration complete: {len(new_encodings)} new + {len(existing_encodings)} existing = {len(all_encodings)} total encodings")
        else:
            active_captures[student_id]["status"] = "incomplete"
            logger.warning(f"Student {student_id} captured only {len(new_encodings)}/{target_frames} frames")

    except Exception as e:
        logger.error(f"Error in initial capture: {e}")
        active_captures[student_id] = {"status": "error", "message": str(e)}
    finally:
        cam.stop()
        db.close()


async def run_extended_capture(student_id: int, camera_source: str):
    """
    Records for up to 10 minutes (600s), extracting 1 frame every 3 seconds.
    Saves whatever is collected if stopped early.
    """
    if student_id in active_extended_captures and active_extended_captures[student_id]["status"] == "running":
        return

    active_extended_captures[student_id] = {"status": "running", "count": 0, "elapsed": 0, "message": "Initializing camera..."}
    
    db = SessionLocal()
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        active_extended_captures[student_id] = {"status": "error", "message": "Student not found."}
        db.close()
        return

    existing_encodings = []
    if student.face_encodings:
        existing_encodings = [np.array(enc) for enc in student.face_encodings]

    new_encodings = []
    cam = CameraSource(source=camera_source)
    if not cam.start():
        active_extended_captures[student_id] = {"status": "error", "message": "Failed to open camera."}
        db.close()
        return

    active_extended_captures[student_id]["message"] = "Recording..."
    
    start_time = time.time()
    max_duration = 600.0
    frame_interval = 0.5
    last_capture_time = 0

    try:
        for frame in cam.get_frame():
            # Save jpeg frame for streaming
            ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 50])
            if ret:
                active_frames[student_id] = buffer.tobytes()
            
            current_time = time.time()
            elapsed = current_time - start_time
            active_extended_captures[student_id]["elapsed"] = int(elapsed)

            state = active_extended_captures[student_id]["status"]
            if state == "stopped" or elapsed > max_duration:
                break

            # Check if it's time to extract a frame
            if current_time - last_capture_time >= frame_interval:
                last_capture_time = current_time
                
                # Validate
                is_valid, reason, encoding = validate_frame(frame, existing_encodings + new_encodings)
                
                if is_valid:
                    new_encodings.append(encoding)
                    active_extended_captures[student_id]["count"] = len(new_encodings)
                    active_extended_captures[student_id]["message"] = "Extracted valid frame"
                else:
                    active_extended_captures[student_id]["message"] = f"Invalid: {reason}"

            # Async sleep
            await asyncio.sleep(0.1)

        # Save collected encodings (even if stopped early)
        if len(new_encodings) > 0:
            all_encodings = existing_encodings + new_encodings
            student.face_encodings = [enc.tolist() for enc in all_encodings]
            db.commit()
            active_extended_captures[student_id]["message"] = f"Saved {len(new_encodings)} new encodings."
        else:
            active_extended_captures[student_id]["message"] = "No valid frames extracted."

        active_extended_captures[student_id]["status"] = "completed"

    except Exception as e:
        logger.error(f"Error in extended capture: {e}")
        active_extended_captures[student_id] = {"status": "error", "message": str(e)}
    finally:
        cam.stop()
        db.close()
