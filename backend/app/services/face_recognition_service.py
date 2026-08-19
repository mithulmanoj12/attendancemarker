"""Face recognition service — FaceNet-based encoding generation and face matching.

Uses facenet-pytorch (MTCNN for detection, InceptionResnetV1 for embeddings).
No dlib or C++ compiler required.
"""

import logging
from typing import Optional

import cv2
import numpy as np
import torch
from PIL import Image

from app.config import settings

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Lazy-loaded singletons for the neural networks
# ─────────────────────────────────────────────

_mtcnn = None
_resnet = None
_device = None


def _get_device() -> torch.device:
    """Select the best available device (CUDA > CPU)."""
    global _device
    if _device is None:
        _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info("FaceNet device: %s", _device)
    return _device


def _get_mtcnn():
    """Return the singleton MTCNN face detector.
    
    Optimized for real-time video streams:
    - min_face_size=20: Detects smaller faces (better for classroom)
    - thresholds relaxed: [0.5, 0.6, 0.6] for better recall
    """
    global _mtcnn
    if _mtcnn is None:
        from facenet_pytorch import MTCNN
        device = _get_device()
        _mtcnn = MTCNN(
            keep_all=True,
            device=device,
            min_face_size=20,  # Detect smaller faces (reduced from 40)
            thresholds=[0.5, 0.6, 0.6],  # More lenient detection (better recall)
            post_process=True,  # Returns normalised face tensors
        )
        logger.info("MTCNN face detector loaded on %s (optimized for video streams)", device)
    return _mtcnn


def _get_resnet():
    """Return the singleton InceptionResnetV1 embedding model."""
    global _resnet
    if _resnet is None:
        from facenet_pytorch import InceptionResnetV1
        device = _get_device()
        _resnet = InceptionResnetV1(pretrained="vggface2").eval().to(device)
        logger.info("InceptionResnetV1 (vggface2) loaded on %s", device)
    return _resnet


# ─────────────────────────────────────────────
# Public helpers
# ─────────────────────────────────────────────

def is_available() -> bool:
    """Return True if the facenet_pytorch library is importable."""
    try:
        import facenet_pytorch  # noqa: F401
        return True
    except ImportError:
        return False


# ─────────────────────────────────────────────
# Face detection
# ─────────────────────────────────────────────

def _load_haar_cascade() -> cv2.CascadeClassifier:
    """Load OpenCV Haar cascade for fallback face detection."""
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        logger.warning("Failed to load Haar cascade from %s", cascade_path)
    return cascade


def _fallback_detect_faces(frame_rgb: np.ndarray) -> list[list[int]]:
    """Fallback face detection when MTCNN fails to find any faces."""
    cascade = _load_haar_cascade()
    if cascade.empty():
        return []

    gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=4,
        minSize=(40, 40),
        flags=cv2.CASCADE_SCALE_IMAGE,
    )

    if len(faces) == 0:
        return []

    return [[int(x), int(y), int(x + w), int(y + h)] for (x, y, w, h) in faces]


def detect_faces(frame_rgb: np.ndarray) -> tuple[list, list]:
    """Detect faces and return (boxes, probabilities).

    Args:
        frame_rgb: HxWx3 numpy array in RGB order.

    Returns:
        boxes: list of [x1, y1, x2, y2] in pixel coords, or empty list.
        probs: list of detection confidence floats.
    """
    mtcnn = _get_mtcnn()
    pil_img = Image.fromarray(frame_rgb)
    boxes, probs = mtcnn.detect(pil_img)

    if boxes is None or len(boxes) == 0:
        boxes = _fallback_detect_faces(frame_rgb)
        probs = [1.0] * len(boxes)
    else:
        boxes = boxes.tolist()
        probs = probs.tolist() if probs is not None else [1.0] * len(boxes)

    return boxes, probs


def extract_face_tensors(frame_rgb: np.ndarray) -> tuple[list, list]:
    """Detect faces and return cropped+aligned face tensors ready for embedding.

    Returns:
        face_tensors: list of torch.Tensor (each 3x160x160), or empty list.
        boxes: list of [x1, y1, x2, y2].
    """
    mtcnn = _get_mtcnn()
    pil_img = Image.fromarray(frame_rgb)

    boxes, probs = mtcnn.detect(pil_img, landmarks=False)
    if boxes is None or len(boxes) == 0:
        boxes = _fallback_detect_faces(frame_rgb)

    if boxes is None or len(boxes) == 0:
        return [], []

    # Use MTCNN's extract method to get aligned face crops without running detection twice
    faces = mtcnn.extract(pil_img, boxes, save_path=None)
    if faces is None:
        return [], []

    return faces, boxes.tolist()


# ─────────────────────────────────────────────
# Embedding generation
# ─────────────────────────────────────────────

def generate_embedding_from_tensor(face_tensor: torch.Tensor) -> np.ndarray:
    """Generate a 512-d embedding from an aligned face tensor (3x160x160).

    Returns:
        512-d numpy array.
    """
    resnet = _get_resnet()
    device = _get_device()

    if face_tensor.dim() == 3:
        face_tensor = face_tensor.unsqueeze(0)  # Add batch dim

    face_tensor = face_tensor.to(device)

    with torch.no_grad():
        embedding = resnet(face_tensor)

    return embedding.cpu().numpy().flatten()


def generate_embedding_from_frame(frame_rgb: np.ndarray) -> Optional[np.ndarray]:
    """Detect a single face in a frame and return its 512-d embedding.

    Returns None if zero or 2+ faces are found.
    """
    face_tensors, boxes = extract_face_tensors(frame_rgb)

    if len(face_tensors) == 0:
        return None

    # For single-face encoding (registration), require exactly one face
    if isinstance(face_tensors, (list, tuple)):
        if len(face_tensors) != 1:
            return None # Multiple faces or 0 faces
        face_tensor = face_tensors[0]
    elif isinstance(face_tensors, torch.Tensor):
        if face_tensors.dim() == 4 and face_tensors.shape[0] != 1:
            return None  # Multiple faces
        face_tensor = face_tensors[0] if face_tensors.dim() == 4 else face_tensors
    else:
        return None

    return generate_embedding_from_tensor(face_tensor)


# ─────────────────────────────────────────────
# Distance / similarity utilities
# ─────────────────────────────────────────────

def face_distance(known_encodings: list[np.ndarray], face_encoding: np.ndarray) -> np.ndarray:
    """Compute Euclidean distances between a face encoding and a list of known encodings.

    Args:
        known_encodings: List of 512-d numpy arrays.
        face_encoding: A single 512-d numpy array.

    Returns:
        Array of distances (lower = more similar).
    """
    if len(known_encodings) == 0:
        return np.array([])

    known = np.array(known_encodings)
    return np.linalg.norm(known - face_encoding, axis=1)


def distance_to_confidence(distance: float) -> float:
    """Convert a FaceNet Euclidean distance to a confidence percentage (0–100).

    FaceNet distances typically range from 0.0 (identical) to ~1.6 (very different).
    
    Calibration for InceptionResnetV1 (vggface2 pretrained):
    - Same person: typically 0.0–0.5
    - Different persons: typically 0.8–1.6
    - Optimal threshold: ~0.6 distance = ~62% confidence
    """
    confidence = max(0.0, 1.0 - (distance / 1.6))
    return round(confidence * 100, 2)


# ─────────────────────────────────────────────
# High-level matching (used by live attendance)
# ─────────────────────────────────────────────

def match_faces(
    frame_rgb: np.ndarray,
    known_encodings: list[np.ndarray],
    known_ids: list[int],
    tolerance: float | None = None,
) -> list[dict]:
    """Detect faces in a video frame and match them against known encodings.

    Args:
        frame_rgb: HxWx3 numpy array in RGB order.
        known_encodings: List of known 512-d face embeddings.
        known_ids: Corresponding student IDs for each encoding.
        tolerance: Max Euclidean distance to consider a match.
                   Defaults to 0.6 for FaceNet InceptionResnetV1.
                   This aligns with the distance_to_confidence scale.

    Returns:
        List of dicts with keys: student_id, confidence, location (top, right, bottom, left)
    """
    if tolerance is None:
        tolerance = float(settings.FACE_RECOGNITION_TOLERANCE)

    # Detect + get aligned faces
    face_tensors, boxes = extract_face_tensors(frame_rgb)
    if len(boxes) == 0:
        return []

    resnet = _get_resnet()
    device = _get_device()

    # Batch-embed all detected faces
    if isinstance(face_tensors, (list, tuple)):
        face_tensors = torch.stack(face_tensors).to(device)
    elif isinstance(face_tensors, torch.Tensor):
        if face_tensors.dim() == 3:
            face_tensors = face_tensors.unsqueeze(0)
        face_tensors = face_tensors.to(device)
    else:
        return []

    with torch.no_grad():
        embeddings = resnet(face_tensors).cpu().numpy()

    results = []
    for i, (embedding, box) in enumerate(zip(embeddings, boxes)):
        x1, y1, x2, y2 = [int(c) for c in box]
        # Convert to (top, right, bottom, left) format for frontend compatibility
        location = (y1, x2, y2, x1)

        if len(known_encodings) == 0:
            results.append({
                "student_id": None,
                "confidence": 0.0,
                "location": location,
            })
            continue

        distances = face_distance(known_encodings, embedding)
        best_idx = int(np.argmin(distances))
        best_distance = distances[best_idx]
        confidence = distance_to_confidence(best_distance)

        if best_distance <= tolerance:
            results.append({
                "student_id": known_ids[best_idx],
                "confidence": confidence,
                "location": location,
            })
        else:
            results.append({
                "student_id": None,
                "confidence": confidence,
                "location": location,
            })

    return results
