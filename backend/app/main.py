from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.database import engine, Base
from app.config import settings

# Import all models so Base.metadata knows about them
from app.models import *  # noqa: F401, F403

# Create all tables (will be replaced by Alembic migrations later)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Classroom Attendance System",
    description="Automated attendance marking using real-time face recognition.",
    version="1.0.0",
)

# CORS — allow the React frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded student photos as static files
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


@app.get("/", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"success": True, "data": {"status": "running", "version": "1.0.0"}}


# ─── Register Routers ───────────────────────────
from app.routers import auth, students, subjects, slots, attendance, admin
from app.routers import settings as settings_router

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(subjects.router)
app.include_router(slots.router)
app.include_router(attendance.router)
app.include_router(settings_router.router)
app.include_router(admin.router)

