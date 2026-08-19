"""Simulated Alert Service for Absentee Notifications."""

def send_absentee_alert(student_name: str, registration_number: str, subject_name: str, session_date: str):
    """
    Simulates sending an SMS or Email alert to the teacher/parents
    notifying them that the student was marked absent.
    """
    message = (
        f"🚨 ABSENTEE ALERT: {student_name} ({registration_number}) "
        f"was marked absent for {subject_name} on {session_date}."
    )
    print("\n" + "=" * 60)
    print(message)
    print("=" * 60 + "\n")
