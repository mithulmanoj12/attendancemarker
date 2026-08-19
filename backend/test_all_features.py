import requests
import random
import time

BASE_URL = "http://localhost:8000"

def run_tests():
    suffix = str(int(time.time()))[-4:]
    print("Testing backend endpoints...")
    
    # 1. Health check
    try:
        r = requests.get(f"{BASE_URL}/")
        print("Health Check:", r.json())
    except Exception as e:
        print("Failed to connect:", e)
        return

    # 2. Login
    print("\n--- Login ---")
    try:
        r = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "teacher@test.com",
            "password": "password123"
        })
        print("Status:", r.status_code)
        if r.status_code == 200:
            token = r.json().get("data", {}).get("access_token")
            print("Login successful.")
        else:
            print("Login failed:", r.text)
            return
    except Exception as e:
        print("Exception during login:", e)
        return

    headers = {"Authorization": f"Bearer {token}"}

    # 3. Settings
    print("\n--- Settings ---")
    r = requests.get(f"{BASE_URL}/api/settings/", headers=headers)
    print("GET Settings:", r.status_code, r.text)
    
    r = requests.patch(f"{BASE_URL}/api/settings/", json={"capture_window_seconds": 120}, headers=headers)
    print("PATCH Settings:", r.status_code, r.text)
    
    # 4. Subjects
    print("\n--- Subjects ---")
    r = requests.post(f"{BASE_URL}/api/subjects/", json={"subject_code": f"SUB{suffix}", "subject_name": f"Test Subject {suffix}"}, headers=headers)
    print("POST Subject:", r.status_code, r.text)
    subject_id = None
    if r.status_code == 200:
        subject_id = r.json().get("data", {}).get("id")
    
    r = requests.get(f"{BASE_URL}/api/subjects/", headers=headers)
    print("GET Subjects:", r.status_code, r.text)

    # 5. Slots
    print("\n--- Slots ---")
    start_time = "00:00"
    end_time = "23:59"
    r = requests.post(f"{BASE_URL}/api/slots/", json={"slot_name": f"Slot {suffix}", "start_time": start_time, "end_time": end_time}, headers=headers)
    print("POST Slot:", r.status_code, r.text)
    slot_id = None
    if r.status_code == 200:
        slot_id = r.json().get("data", {}).get("id")

    r = requests.get(f"{BASE_URL}/api/slots/", headers=headers)
    print("GET Slots:", r.status_code, r.text)

    # 6. Students
    print("\n--- Students ---")
    r = requests.post(f"{BASE_URL}/api/students/", json={
        "name": f"Test Student {suffix}",
        "email": f"student{suffix}@test.com",
        "registration_number": f"REG{suffix}",
        "subject_ids": [subject_id] if subject_id else []
    }, headers=headers)
    print("POST Student:", r.status_code, r.text)
    student_id = None
    if r.status_code == 200:
        student_id = r.json().get("data", {}).get("id")
    
    r = requests.get(f"{BASE_URL}/api/students/", headers=headers)
    print("GET Students:", r.status_code, r.text)

    # 7. Registration Capture
    if student_id:
        print("\n--- Student Registration Capture ---")
        r = requests.post(f"{BASE_URL}/api/students/{student_id}/capture/start", json={"camera_source": "fake_cam"}, headers=headers)
        print("POST Capture Start:", r.status_code, r.text)
        
        time.sleep(2) # let it run a bit
        
        r = requests.post(f"{BASE_URL}/api/students/{student_id}/capture/stop", headers=headers)
        print("POST Capture Stop:", r.status_code, r.text)
        
        # 8. Add More Data Capture
        print("\n--- Student Add More Data Capture ---")
        r = requests.post(f"{BASE_URL}/api/students/{student_id}/add-data/start", json={"camera_source": "fake_cam"}, headers=headers)
        print("POST Add Data Start:", r.status_code, r.text)
        
        time.sleep(2)
        
        r = requests.post(f"{BASE_URL}/api/students/{student_id}/add-data/stop", headers=headers)
        print("POST Add Data Stop:", r.status_code, r.text)
        
    # 9. Sessions
    if subject_id and slot_id:
        print("\n--- Sessions ---")
        r = requests.post(f"{BASE_URL}/api/attendance/sessions/start", json={"subject_id": subject_id, "slot_id": slot_id}, headers=headers)
        print("POST Session:", r.status_code, r.text)
        session_id = None
        if r.status_code == 200:
            session_id = r.json().get("data", {}).get("id")
            
        r = requests.get(f"{BASE_URL}/api/attendance/sessions", headers=headers)
        print("GET Sessions:", r.status_code, r.text)
        
        if session_id:
            # Note: There is no /api/sessions/{id}/recognized endpoint, the live recognition is via WebSocket /api/attendance/ws/{session_id}
            # So we will just test the records endpoints.
            print("\n--- Records ---")
            r = requests.get(f"{BASE_URL}/api/attendance/sessions/{session_id}/records", headers=headers)
            print("GET Records:", r.status_code, r.text)
            
            # Test Excel Export
            import datetime
            now_str = datetime.datetime.now().strftime("%Y-%m-%d")
            r = requests.get(f"{BASE_URL}/api/attendance/export?subject_id={subject_id}&start_date={now_str}&end_date={now_str}", headers=headers)
            print("GET Export:", r.status_code, len(r.content), "bytes")

if __name__ == "__main__":
    run_tests()
