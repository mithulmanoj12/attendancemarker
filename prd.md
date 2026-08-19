# Product Requirements Document
## AI-Based Classroom Attendance System Using Live Camera and Face Recognition

**Author:** Mithul Jacob Manoj (MGP25MCA-048)
**Department:** Computer Applications, Saintgits College of Engineering
**Program:** MCA 2025–27
**Version:** 1.1
**Date:** May 2026
**SDG Alignment:** SDG 4 — Quality Education

---

## 1. Overview

This document defines the requirements for an AI-powered classroom attendance system that uses real-time face recognition via a live camera feed to automatically mark student attendance. The system eliminates manual roll calls, prevents proxy attendance, and produces structured records accessible through both a web dashboard and Excel exports.

---

## 2. Problem Statement

Traditional attendance methods — manual roll calls, sign-in sheets, or ID card scans — are time-consuming, prone to fraud (proxy attendance), and produce records that are hard to maintain and query. Instructors lose valuable class time, and records are often inconsistent or delayed.

There is a need for a fully automated, contactless, and accurate attendance system that works at the classroom level without requiring any action from students.

---

## 3. Goals and Non-Goals

### Goals
- Automatically detect and identify all students in a classroom using a single live camera feed.
- Mark attendance per subject/course per session without instructor intervention, bound to a pre-defined class hour slot and attendance window duration.
- Allow teachers to define class hour slots (e.g., Period 1: 9:00–9:55 AM) and configure the attendance capture window on the dashboard.
- Allow teachers to register students by capturing their face via the dashboard camera (10 frames auto-captured), with an option to extend the dataset via a 10-minute recording session (1 frame every 3 seconds).
- Store all attendance records in a cloud-hosted backend accessible from anywhere.
- Provide a web dashboard for teachers to view, manage, and export attendance data.
- Export attendance records to Microsoft Excel organized by student name, subject, date, and time.

### Non-Goals
- The system will **not** support fingerprint, RFID, or any non-camera biometric input.
- The system will **not** manage grading, assignments, or any academic records beyond attendance.
- The system will **not** auto-enforce timetable conflicts or validate overlapping class hour slots.
- The system will **not** integrate with an existing college ERP or LMS in this version.
- The system will **not** support multi-camera setups in a single session.

---

## 4. Users

| User | Role | Primary Interaction |
|------|------|---------------------|
| **Teacher / Instructor** | Primary operator | Registers students via camera, starts attendance sessions, monitors live recognition, views/exports records |

> **Note:** Students are registered by the teacher using the dashboard camera — there is no student-facing portal or login.

---

## 5. User Stories

### Teacher
- As a teacher, I want to define class hour slots (e.g., Period 1: 9:00–9:55 AM) on the dashboard, so that each session is tied to a specific time block in the day.
- As a teacher, I want to configure a global attendance capture window duration (e.g., 90 seconds) from the dashboard settings, so that all sessions consistently scan for the same fixed amount of time.
- As a teacher, I want to start an attendance session for a specific subject and class hour slot with one click, so that I don't have to manually configure anything each time.
- As a teacher, I want the system to detect all student faces in the live feed and mark them present automatically, so that I can focus on teaching.
- As a teacher, I want to see a live confirmation on screen as each student is recognized, so that I know the system is working correctly.
- As a teacher, I want to view past attendance records by subject and date on the dashboard, so that I can track trends or report to administration.
- As a teacher, I want to download attendance as an Excel file, so that I can submit or share records easily.
- As a teacher, I want to manually override attendance (mark present/absent) in case of recognition failure.

### Teacher (Registration)
- As a teacher, I want to register a student by entering their details and capturing their face via the live camera on my dashboard, so that I am in full control of the registration process.
- As a teacher, I want the system to automatically capture 10 valid frames of the student's face and show me a live count, so that I know when registration is complete.
- As a teacher, I want to trigger an "Add More Data" session for any student whose recognition is poor, so that I can improve accuracy without re-registering them from scratch.
- As a teacher, I want the extended data session to record the student for up to 10 minutes and extract frames every 3 seconds automatically, so that I get a diverse, evenly spread dataset without manual effort.

---

## 6. Features and Requirements

### 6.1 Student Registration (Teacher-Operated Camera)

| ID | Requirement | Priority |
|----|-------------|----------|
| SR-01 | The teacher must be able to register a student by entering their name, college email, and registration number on the dashboard. | Must Have |
| SR-02 | During registration, the teacher opens a live camera view on the dashboard and captures a dataset of 10 frames of the student's face automatically. | Must Have |
| SR-03 | The system must extract one face encoding per captured frame and validate each frame — rejecting frames where no face is detected, more than one face is detected, or the image is too blurry. | Must Have |
| SR-04 | The system must display a real-time count of valid frames captured during the session (e.g., "7 / 10 valid frames captured"). | Must Have |
| SR-05 | If the number of valid frames captured is below the required minimum (10), the system must alert the teacher and not complete registration until enough valid frames are collected. | Must Have |
| SR-06 | If recognition accuracy for a registered student is poor during attendance, the teacher must be able to trigger an "Add More Data" session for that student. | Must Have |
| SR-07 | The "Add More Data" session records the student on the live camera for up to 10 minutes and extracts one frame every 3 seconds, spread evenly across the full recording duration. | Must Have |
| SR-08 | Frames extracted from the extended recording must pass the same validation as initial registration frames (one face, not blurry) before their encodings are appended to the student's dataset. | Must Have |
| SR-09 | Students must be linked to one or more subjects/courses at the time of registration or any time after by the teacher. | Must Have |

### 6.2 Camera Input and Session Setup

| ID | Requirement | Priority |
|----|-------------|----------|
| CS-01 | The system must support a webcam connected via USB as a camera input source. | Must Have |
| CS-02 | The system must support a smartphone camera connected over Wi-Fi (e.g., via IP webcam app) as a camera input source. | Must Have |
| CS-03 | The teacher must be able to select the camera source before starting a session. | Must Have |
| CS-04 | The teacher must select a subject/course and a class hour slot before starting each attendance session. | Must Have |
| CS-05 | The system must display a live preview of the camera feed before and during the session. | Must Have |
| CS-06 | Good lighting and unobstructed line-of-sight to students are assumed prerequisites; the system should display a warning if video quality is too low. | Should Have |
| CS-07 | The system must prevent starting a session outside the defined time range of the selected class hour slot. | Must Have |

### 6.3 Real-Time Face Detection and Recognition

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-01 | The system must detect all visible faces in the live video frame simultaneously. | Must Have |
| FR-02 | Each detected face must be matched against the registered student database for the selected subject. | Must Have |
| FR-03 | Upon a successful match, the student must be immediately marked as present for that session. | Must Have |
| FR-04 | The recognition process must run for the pre-configured attendance capture window duration (set globally on the dashboard settings) and automatically stop once that duration elapses. | Must Have |
| FR-05 | A visual confirmation (bounding box + student name) must be overlaid on the live feed for each recognized face. | Must Have |
| FR-06 | Unrecognized faces must be flagged on screen during the session (e.g., highlighted in red) to alert the teacher. | Should Have |
| FR-07 | The system must not mark the same student as present more than once per session. | Must Have |
| FR-08 | Recognition confidence score must exceed a configurable threshold (default: 70%) before marking a student present. | Must Have |

### 6.4 Attendance Records and Storage

| ID | Requirement | Priority |
|----|-------------|----------|
| AR-01 | All attendance records must be stored in a cloud-hosted database. | Must Have |
| AR-02 | Each attendance record must store: student name, registration number, subject, class hour slot (e.g., Period 1), date, session start time, and present/absent status. | Must Have |
| AR-03 | Students not detected during a session must be automatically marked as absent after the session ends. | Must Have |
| AR-04 | All records must be accessible from any device via the web dashboard. | Must Have |
| AR-05 | The teacher must be able to manually edit individual attendance records (mark present/absent) after a session. | Must Have |

### 6.5 Web Dashboard

| ID | Requirement | Priority |
|----|-------------|----------|
| WD-01 | The dashboard must allow teachers to log in securely. | Must Have |
| WD-02 | The dashboard must display a list of all past sessions grouped by subject and date. | Must Have |
| WD-03 | For each session, the dashboard must show a student-wise attendance table (present/absent). | Must Have |
| WD-04 | The dashboard must show per-student attendance percentage per subject. | Should Have |
| WD-05 | The teacher must be able to start a new attendance session from the dashboard. | Must Have |
| WD-06 | The dashboard must show a live view of the recognition feed during an active session. | Must Have |
| WD-07 | The teacher must be able to create, edit, and delete class hour slots (e.g., Period 1: 9:00–9:55 AM, Period 2: 10:00–10:55 AM) from the dashboard. | Must Have |
| WD-08 | The dashboard settings must allow the teacher to configure a global attendance capture window duration (e.g., 60 seconds, 90 seconds, 2 minutes) that applies to all sessions. | Must Have |
| WD-09 | When starting a session, the teacher must select both a subject and a class hour slot; the system must only allow this during the valid time range of that slot. | Must Have |
| WD-10 | Past sessions must be filterable and viewable by subject, class hour slot, and date. | Should Have |

### 6.6 Excel Export

| ID | Requirement | Priority |
|----|-------------|----------|
| XL-01 | The teacher must be able to export attendance records for a specific subject and date range as a `.xlsx` file. | Must Have |
| XL-02 | The exported file must be organized with columns: Student Name, Registration Number, Date, Class Hour Slot, Session Time, Subject, Status (Present/Absent). | Must Have |
| XL-03 | Exports must be downloadable directly from the web dashboard. | Must Have |

---

## 7. Technical Stack

| Layer | Technology |
|-------|------------|
| **Face Detection & Recognition** | Python, OpenCV, `face_recognition` library (dlib-based) |
| **Backend / API** | Python (Flask or FastAPI) |
| **Frontend / Dashboard** | To be decided (React recommended) |
| **Database** | Cloud-hosted (e.g., PostgreSQL on a cloud provider) |
| **Camera Input** | USB Webcam (OpenCV `cv2.VideoCapture`) / Smartphone over Wi-Fi (IP Webcam stream via HTTP) |
| **Export** | `openpyxl` or `pandas` for `.xlsx` generation |
| **Hosting** | Cloud (e.g., AWS / GCP / Render / Railway) |

---

## 8. System Architecture (High Level)

```
[Smartphone / Webcam]
        |
        v
[Python Face Recognition Engine]
   - OpenCV live feed capture
   - face_recognition detection & matching
   - Confidence thresholding
        |
        v
[Flask / FastAPI Backend]
   - Session management
   - Student database queries
   - Attendance write/read APIs
        |
   _____|_____
  |           |
  v           v
[Cloud DB]  [Web Dashboard]
(PostgreSQL) (Teacher UI — Sessions, Records, Live Feed)
                  |
                  v
           [Excel Export (.xlsx)]
```

---

## 9. Constraints and Assumptions

- The classroom must have adequate, consistent lighting for reliable face detection.
- Students must register before their first class; unregistered students cannot be recognized.
- A stable internet connection is required on the device running the recognition engine (for cloud sync).
- For smartphone input, both the phone and the host machine must be on the same Wi-Fi network, or the phone must stream over a public URL.
- The system is designed for indoor, fixed-camera classroom environments — it is not intended for outdoor or moving-camera use.
- One camera per classroom session is supported in v1.

---

## 10. Out of Scope (Future Versions)

- Student-facing attendance view (students checking their own records).
- Multi-camera support per classroom.
- ERP / LMS integration.
- Automated alerts to students for low attendance percentage.
- Offline mode with sync-on-reconnect.
- Mobile app for teachers.

---

## 11. Success Metrics

| Metric | Target |
|--------|--------|
| Face recognition accuracy | ≥ 90% under normal classroom lighting |
| Time to complete attendance for a 30-student class | ≤ 60 seconds |
| False positive rate (wrong student marked present) | < 1% |
| System uptime | ≥ 99% during college hours |
| Student self-registration completion rate | ≥ 95% of enrolled students before first class |

---

*Document prepared for academic project submission — Saintgits College of Engineering, Department of Computer Applications.*