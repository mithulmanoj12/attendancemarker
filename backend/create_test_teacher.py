import sys
import os

# Add the backend directory to sys.path so we can import app modules
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal, Base, engine
from app.models import Teacher
from app.services.auth_service import hash_password

def setup():
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if the test teacher exists
        teacher = db.query(Teacher).filter(Teacher.email == "teacher@test.com").first()
        if not teacher:
            teacher = Teacher(
                name="Test Teacher",
                email="teacher@test.com",
                password_hash=hash_password("password123"),
            )
            db.add(teacher)
            db.commit()
            print("Successfully created test teacher account!")
            print("Email: teacher@test.com")
            print("Password: password123")
        else:
            print("Test teacher account already exists.")
            print("Email: teacher@test.com")
            print("Password: password123")
    finally:
        db.close()

if __name__ == "__main__":
    setup()
