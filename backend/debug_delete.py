"""Quick script to debug why student delete fails."""
import sys
sys.path.insert(0, ".")

from app.database import SessionLocal
from app.models import Student, AttendanceRecord, StudentSubject

db = SessionLocal()

student_id = 1
student = db.query(Student).filter(Student.id == student_id).first()
if not student:
    print(f"Student {student_id} not found")
    db.close()
    sys.exit(0)

print(f"Found student: {student.name} (id={student.id})")

# Check related records
att_records = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == student_id).count()
subj_records = db.query(StudentSubject).filter(StudentSubject.student_id == student_id).count()

print(f"  AttendanceRecords: {att_records}")
print(f"  StudentSubject enrollments: {subj_records}")

# Attempt delete
try:
    deleted_att = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == student_id).delete(synchronize_session=False)
    deleted_subj = db.query(StudentSubject).filter(StudentSubject.student_id == student_id).delete(synchronize_session=False)
    print(f"  Deleted attendance records: {deleted_att}")
    print(f"  Deleted subject enrollments: {deleted_subj}")
    
    db.delete(student)
    db.commit()
    print(f"SUCCESS: Student {student.name} deleted")
except Exception as e:
    db.rollback()
    print(f"FAILED: {type(e).__name__}: {e}")

db.close()
