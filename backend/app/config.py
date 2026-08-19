import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    # Database — defaults to SQLite for local dev; set DATABASE_URL in .env for PostgreSQL
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./attendance.db",
    )

    # JWT Authentication
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480")
    )

    # Face Recognition
    FACE_RECOGNITION_TOLERANCE: float = float(
        os.getenv("FACE_RECOGNITION_TOLERANCE", "0.6")
    )
    # Confidence threshold as percentage (0-100).
    # With FaceNet tolerance of 0.6, this gives ~62.5% confidence.
    # Set to 60% to allow slight variations in lighting/angle.
    CONFIDENCE_THRESHOLD: int = int(os.getenv("CONFIDENCE_THRESHOLD", "60"))

    # Attendance
    DEFAULT_CAPTURE_WINDOW_SECONDS: int = int(
        os.getenv("DEFAULT_CAPTURE_WINDOW_SECONDS", "90")
    )

    # Upload
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads/student_photos")


settings = Settings()
