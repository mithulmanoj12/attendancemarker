"""Frame validation rules for face dataset extraction.

Uses FaceNet (facenet-pytorch) for face detection and encoding.
"""

import cv2
import numpy as np
import torch
from PIL import Image

from app.services.face_recognition_service import (
    _get_mtcnn,
    _get_resnet,
    _get_device,
    detect_faces,
    face_distance,
)


def validate_frame(
    frame: np.ndarray,
    existing_encodings: list = None,
    blur_threshold: float = 20.0,
) -> tuple[bool, str, np.ndarray]:
    """Validate a camera frame for dataset extraction.

    Checks:
        1. Resolution >= 80x80 (relaxed for video frames)
        2. Not too blurry (Laplacian variance >= threshold)
        3. Exactly one face detected
        4. Successfully extracts a 512-d embedding
        5. Not a near-duplicate of any existing encoding

    Returns:
        (is_valid, reason_if_invalid, face_encoding_or_None)
    """
    # 1. Resolution Check (relaxed from 100x100 to 80x80)
    height, width = frame.shape[:2]
    if height < 80 or width < 80:
        return False, "Resolution too low (< 80x80)", None

    # 2. Blur Check (relaxed threshold from 40 to 20 for video streams)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    if variance < blur_threshold:
        return False, f"Image too blurry (variance {variance:.1f} < {blur_threshold})", None

    # 3. Face Detection — must have exactly one face
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    boxes, probs = detect_faces(rgb_frame)

    if not boxes or len(boxes) == 0:
        return False, "No face detected", None
    elif len(boxes) > 1:
        return False, f"Multiple faces detected ({len(boxes)})", None

    # 4. Extract aligned face tensor and generate embedding
    mtcnn = _get_mtcnn()
    pil_img = Image.fromarray(rgb_frame)
    face_tensor = mtcnn(pil_img)  # Returns aligned face crop(s)
    if face_tensor is None:
        return False, "Failed to extract face crop", None

    # face_tensor shape: (N, 3, 160, 160) or (3, 160, 160)
    if face_tensor.dim() == 4:
        face_tensor = face_tensor[0]  # Take first (only) face

    resnet = _get_resnet()
    device = _get_device()

    face_input = face_tensor.unsqueeze(0).to(device)
    with torch.no_grad():
        embedding = resnet(face_input).cpu().numpy().flatten()

    # 5. Duplicate Check (relaxed threshold from 0.4 to 0.3)
    if existing_encodings and len(existing_encodings) > 0:
        distances = face_distance(existing_encodings, embedding)
        min_dist = min(distances)
        if min_dist < 0.3:
            return False, f"Duplicate frame (distance {min_dist:.3f} < 0.3)", None

    return True, "Valid", embedding
