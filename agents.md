# CLAUDE.md — AI-Based Classroom Attendance System

This file is the single source of truth for building this project. Read it fully before writing any code. Follow every instruction here precisely and consistently across all files you generate.

---

## Project Summary

Build a cloud-hosted, AI-powered classroom attendance system. A teacher places a camera (webcam or smartphone) at the front of a classroom, selects a subject and class hour slot on a web dashboard, and starts an attendance session. The system captures the live feed, detects all student faces simultaneously, matches them against a registered database, and marks attendance automatically — all within a globally pre-configured capture window duration.

Student registration is fully teacher-operated: the teacher opens a registration view on the dashboard, has the student sit in front of the camera, and the system automatically captures 10 valid frames to build the student's face dataset. If recognition quality is poor later, the teacher can trigger an "Add More Data" session that records the student for up to 10 minutes and extracts one frame every 3 seconds evenly across the recording.

All records are stored in a cloud database and viewable/exportable via the web dashboard. There is no student-facing portal or login of any kind.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Face Detection & Recognition | Python, OpenCV (`cv2`), `face_recognition` (dlib-based) |
| Backend API | Python, FastAPI |
| Frontend / Dashboard | React (with Tailwind CSS) |
| Database | PostgreSQL (cloud-hosted, e.g. Supabase or Render Postgres) |
| Camera — Webcam | OpenCV `cv2.VideoCapture(0)` |
| Camera — Smartphone | HTTP MJPEG stream via IP Webcam app (`cv2.VideoCapture("http://...")`) |
| Excel Export | `openpyxl` |
| Auth | JWT-based (teacher login) |
| Hosting | Cloud (Render / Railway / AWS / GCP) |

---

## Project Structure

```
attendance-system/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── config.py                # Env vars, DB URL, JWT secret, settings
│   ├── database.py              # SQLAlchemy engine + session
│   ├── models/
│   │   ├── teacher.py           # Teacher ORM model
│   │   ├── student.py           # Student ORM model
│   │   ├── subject.py           # Subject ORM model
│   │   ├── class_slot.py        # ClassSlot ORM model
│   │   ├── session.py           # AttendanceSession ORM model
│   │   └── record.py            # AttendanceRecord ORM model
│   ├── schemas/
│   │   ├── teacher.py           # Pydantic schemas for teacher
│   │   ├── student.py           # Pydantic schemas for student
│   │   ├── subject.py
│   │   ├── class_slot.py
│   │   ├── session.py
│   │   └── record.py
│   ├── routers/
│   │   ├── auth.py              # Login, JWT issue
│   │   ├── students.py          # Registration, dataset capture, add-more-data
│   │   ├── subjects.py          # CRUD for subjects
│   │   ├── class_slots.py       # CRUD for class hour slots
│   │   ├── sessions.py          # Start/stop sessions, live feed trigger
│   │   ├── records.py           # View, edit, export attendance records
│   │   └── settings.py          # Global settings (capture window duration)
│   ├── services/
│   │   ├── face_engine.py       # Core face detection + recognition logic
│   │   ├── camera.py            # Camera source abstraction (USB / Wi-Fi)
│   │   ├── dataset.py           # Frame capture, validation, encoding storage
│   │   └── export.py            # Excel export generation
│   ├── utils/
│   │   ├── auth.py              # JWT helpers
│   │   └── frame.py             # Frame quality validation (blur, face count)
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Students.jsx              # Student list + register new student
│   │   │   ├── RegisterStudent.jsx       # Teacher-operated camera capture flow
│   │   │   ├── AddStudentData.jsx        # Extended 10-min recording session
│   │   │   ├── StartSession.jsx
│   │   │   ├── LiveSession.jsx
│   │   │   ├── Records.jsx
│   │   │   ├── ClassSlots.jsx
│   │   │   └── Settings.jsx
│   │   ├── components/
│   │   │   ├── LiveFeed.jsx
│   │   │   ├── FrameCaptureOverlay.jsx   # Shows bounding box + valid frame count
│   │   │   ├── AttendanceTable.jsx
│   │   │   ├── ExportButton.jsx
│   │   │   └── Navbar.jsx
│   │   ├── api/
│   │   │   └── client.js                 # Axios instance + all API calls
│   │   └── App.jsx
│   ├── package.json
│   └── tailwind.config.js
│
├── .env                              # Never commit — see env vars section
├── docker-compose.yml                # Optional local dev setup
└── README.md
```

---

## Database Schema

### `teachers`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| name | VARCHAR | |
| email | VARCHAR UNIQUE | College email |
| password_hash | VARCHAR | bcrypt |
| created_at | TIMESTAMP | |

### `students`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| name | VARCHAR | |
| email | VARCHAR UNIQUE | College email |
| reg_number | VARCHAR UNIQUE | e.g. MGP25MCA-048 |
| face_encodings | JSONB | List of 128-d face encoding arrays |
| created_at | TIMESTAMP | |

### `subject_enrollments` (join table)
| Column | Type | Notes |
|--------|------|-------|
| student_id | UUID FK → students | |
| subject_id | UUID FK → subjects | |

### `subjects`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| name | VARCHAR | e.g. "Operating Systems" |
| teacher_id | UUID FK → teachers | |

### `class_slots`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| label | VARCHAR | e.g. "Period 1" |
| start_time | TIME | e.g. 09:00 |
| end_time | TIME | e.g. 09:55 |
| teacher_id | UUID FK → teachers | |

### `settings`
| Column | Type | Notes |
|--------|------|-------|
| teacher_id | UUID PK FK → teachers | One row per teacher |
| capture_window_seconds | INTEGER | Default: 90 |
| confidence_threshold | FLOAT | Default: 0.70 |

### `attendance_sessions`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| teacher_id | UUID FK | |
| subject_id | UUID FK | |
| class_slot_id | UUID FK | |
| date | DATE | |
| started_at | TIMESTAMP | |
| ended_at | TIMESTAMP | Null until session ends |
| status | ENUM | `active`, `completed` |

### `attendance_records`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| session_id | UUID FK → attendance_sessions | |
| student_id | UUID FK → students | |
| status | ENUM | `present`, `absent` |
| marked_at | TIMESTAMP | Null if absent |
| manually_overridden | BOOLEAN | Default false |

---

## Backend — Key Implementation Rules

### Face Engine (`services/face_engine.py`)

- Use `face_recognition.face_locations()` with `model="hog"` for CPU environments; switch to `model="cnn"` only if GPU is available.
- Use `face_recognition.face_encodings()` to get 128-d encodings for each detected face.
- Compare against all registered encodings for students enrolled in the active session's subject using `face_recognition.compare_faces()` with a tolerance matching `1 - confidence_threshold` from settings.
- Use `face_recognition.face_distance()` for confidence scoring — convert distance to confidence as `confidence = 1 - distance`.
- Only mark present if `confidence >= settings.confidence_threshold`.
- Process frames in a loop until `time.time() - session_start >= capture_window_seconds`.
- Deduplicate: once a student is marked present in a session, skip all further detections of their face.
- After the capture window ends, auto-mark all enrolled students not yet marked as `absent`.

### Camera (`services/camera.py`)

- Abstract camera source behind a single `get_frame()` generator.
- For USB webcam: `cv2.VideoCapture(0)`.
- For smartphone Wi-Fi stream: `cv2.VideoCapture("http://<ip>:<port>/video")` — the URL is set per session via the API.
- Expose a `/api/sessions/{id}/stream` endpoint that serves an MJPEG stream to the frontend for the live feed preview.
- On low video quality (average frame brightness < threshold or no faces detected in first 10 seconds), emit a warning via WebSocket or SSE to the frontend.

### Session Start Validation (`routers/sessions.py`)

- Before creating a session, check:
  1. The selected `class_slot_id` belongs to the authenticated teacher.
  2. The current server time falls within `class_slot.start_time` and `class_slot.end_time`.
  3. No active session already exists for the same subject + slot + date.
- If any check fails, return HTTP 400 with a clear error message. Do not start the session.

### Auth (`routers/auth.py`)

- Teachers log in with email + password.
- Return a signed JWT (HS256) with `teacher_id` and expiry of 8 hours.
- All routes require a valid JWT via a `Depends(get_current_teacher)` dependency — there are no public routes.

### Frame Validation (`utils/frame.py`)

- Every captured frame (from initial registration or extended recording) must pass all of the following before its encoding is stored:
  - `face_recognition.face_locations()` must detect **exactly one** face — reject if 0 or 2+ faces.
  - Image resolution must be at least 100×100 px.
  - Laplacian variance of the frame must exceed a blur threshold (default: 100.0) — reject blurry frames.
  - The encoding must not be a near-duplicate of any encoding already stored for this student (reject if `face_distance < 0.3` against any existing encoding).
- Return a `FrameValidationResult` with `valid: bool` and `reason: str` for rejected frames so the frontend can display meaningful feedback.

### Dataset Capture (`services/dataset.py`)

#### Initial Registration (10-frame capture)
- Open the camera stream and continuously read frames.
- For each frame, run `validate_frame()` from `utils/frame.py`.
- On a valid frame: compute the 128-d encoding and append to a temporary list; increment a valid frame counter.
- Emit the current valid frame count to the frontend in real time via SSE on `/api/students/register/stream`.
- Stop automatically once 10 valid frames are collected.
- If 10 valid frames are not collected within a reasonable time (configurable, default 60 seconds), return a partial result with the count so far — do not save and prompt the teacher to retry.
- On success, persist all 10 encodings to `students.face_encodings` in the DB and mark registration as complete.
- Raw frames are **never stored** — only the computed encodings are persisted.

#### Extended Data Session (Add More Data — up to 10 minutes)
- Triggered by the teacher from the student detail page when recognition accuracy is poor.
- Record the live camera stream for up to 10 minutes (600 seconds).
- Extract one frame every 3 seconds evenly across the full recording: `frame_interval = total_duration / num_expected_frames`.
- Each extracted frame must pass `validate_frame()` before its encoding is appended.
- Emit live progress (frames extracted so far, valid count) via SSE.
- The teacher can stop the session early; only valid encodings collected up to that point are saved.
- Append all valid new encodings to the existing `students.face_encodings` list in the DB.

### Excel Export (`services/export.py`)

- Use `openpyxl` to build the `.xlsx` file in memory.
- Columns (in order): Student Name, Registration Number, Subject, Class Hour Slot, Date, Session Start Time, Status (Present / Absent).
- Accept filters: `subject_id`, `date_from`, `date_to` as query params.
- Return as a streaming response with `Content-Disposition: attachment; filename="attendance_<subject>_<date>.xlsx"`.

---

## Frontend — Key Implementation Rules

### Students List (`/students` — teacher only)

- Table of all registered students: name, reg number, subjects enrolled, number of face encodings stored, registration status (complete / incomplete).
- "Register New Student" button → navigates to `/students/register`.
- "Add More Data" button per row → navigates to `/students/:id/add-data`.
- Students with fewer than 10 encodings should be visually flagged (e.g., amber warning badge).

### Register Student (`/students/register` — teacher only)

- Step 1: Form — student name, college email, registration number, subject enrollment (multi-select).
- Step 2: Camera capture view.
  - Show the live camera feed with `FrameCaptureOverlay` — draws a bounding box around detected faces and shows a counter: "Valid frames: 7 / 10".
  - Frames are captured and validated automatically in the background — teacher does not press a button per frame.
  - Invalid frames show a brief on-screen reason (e.g., "No face detected", "Too blurry", "Duplicate") without interrupting the flow.
  - A progress bar fills as valid frames accumulate.
  - Once 10 valid frames are captured, the system automatically saves and shows a success screen.
  - If 60 seconds elapse without 10 valid frames, show a warning with the current count and offer to retry or cancel.
- Step 3: Confirmation screen — student name, reg number, subjects, encoding count.

### Add More Data (`/students/:id/add-data` — teacher only)

- Show student name and current encoding count before starting.
- "Start Recording" button begins a 10-minute recording session.
- Show a live camera feed with `FrameCaptureOverlay` and a progress indicator: "Frames extracted: 12 | Valid: 10 | Time remaining: 8:24".
- Frames are extracted every 3 seconds automatically — teacher does not intervene.
- "Stop Early" button ends the session and saves valid encodings collected so far.
- On completion, show how many new encodings were added and the new total.

### Dashboard (`/dashboard` — teacher only)

- Show summary cards: total sessions today, total students registered, subjects active.
- Quick-start button: opens a modal to select subject + class hour slot → validates time → launches session.

### Start Session (`/session/start`)

- Dropdown for subject selection.
- Dropdown for class hour slot — slots outside the current time should be visually greyed out and unselectable.
- Camera source selector: "Webcam (USB)" or "Smartphone (Wi-Fi)" with an input for the IP stream URL if Wi-Fi is selected.
- "Start Attendance" button — disabled if current time is outside the selected slot's time range.

### Live Session (`/session/:id/live`)

- Show the MJPEG stream from `/api/sessions/:id/stream` in a `<img>` tag (MJPEG renders natively).
- Show a countdown timer for the capture window duration.
- Show a live list of recognized students that updates in real time via WebSocket or polling every 2 seconds.
- Unrecognized faces should show a "Unknown" label in the feed overlay.
- When the capture window ends, show a summary: X present, Y absent, and a button to go to the records view.

### Records (`/records`)

- Filter bar: subject, class hour slot, date range.
- Table: student name, reg number, slot, date, status (colour-coded: green = present, red = absent).
- Inline edit: click a status cell to toggle present/absent (calls PATCH `/api/records/:id`).
- Export button: triggers download of the filtered records as `.xlsx`.

### Settings (`/settings`)

- Input field: Attendance Capture Window (seconds) — numeric, min 30, max 600.
- Input field: Recognition Confidence Threshold (%) — slider, 50–95%.
- Save button: PATCH `/api/settings`.

### Class Slots (`/slots`)

- Table of existing slots with label, start time, end time.
- Add slot form: label, start time picker, end time picker.
- Edit and delete actions per row.

---

## API Endpoints Reference

### Auth
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/login` | Teacher login, returns JWT |

### Students (Teacher — all require JWT)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/students` | List all registered students |
| POST | `/api/students` | Create student record (name, email, reg number, subjects) |
| GET | `/api/students/{id}` | Get student detail including encoding count |
| DELETE | `/api/students/{id}` | Delete student and all their encodings |
| GET | `/api/students/register/stream` | SSE stream — emits valid frame count during initial registration capture |
| POST | `/api/students/{id}/capture/start` | Begin 10-frame registration capture for a student |
| POST | `/api/students/{id}/capture/stop` | Abort an in-progress registration capture |
| GET | `/api/students/{id}/add-data/stream` | SSE stream — emits progress during extended recording session |
| POST | `/api/students/{id}/add-data/start` | Begin extended 10-minute data recording session |
| POST | `/api/students/{id}/add-data/stop` | Stop extended session early and save collected encodings |

### Subjects (Teacher)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/subjects` | List all subjects for teacher |
| POST | `/api/subjects` | Create subject |
| DELETE | `/api/subjects/{id}` | Delete subject |

### Class Slots (Teacher)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/slots` | List all slots |
| POST | `/api/slots` | Create slot |
| PATCH | `/api/slots/{id}` | Update slot |
| DELETE | `/api/slots/{id}` | Delete slot |

### Settings (Teacher)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/settings` | Get current settings |
| PATCH | `/api/settings` | Update capture window + confidence threshold |

### Sessions (Teacher)
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/sessions` | Start a new session (validates time window) |
| GET | `/api/sessions` | List past sessions (filterable) |
| GET | `/api/sessions/{id}` | Get session details |
| GET | `/api/sessions/{id}/stream` | MJPEG live camera stream |
| GET | `/api/sessions/{id}/recognized` | Poll for live recognized students list |

### Records (Teacher)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/records` | List records (filter by subject, slot, date range) |
| PATCH | `/api/records/{id}` | Manual override present/absent |
| GET | `/api/records/export` | Download filtered records as `.xlsx` |

---

## Environment Variables (`.env`)

```
DATABASE_URL=postgresql://user:password@host:5432/attendance_db
JWT_SECRET=your_jwt_secret_here
JWT_EXPIRY_HOURS=8
CAPTURE_WINDOW_DEFAULT_SECONDS=90
CONFIDENCE_THRESHOLD_DEFAULT=0.70
CORS_ORIGINS=http://localhost:5173,https://your-frontend-domain.com
```

Never hardcode these. Always read from environment.

---

## Coding Standards

- All backend code must have type hints on every function signature.
- Use Pydantic v2 schemas for all request/response validation.
- All database access must go through SQLAlchemy ORM sessions — no raw SQL strings.
- All API errors must return JSON: `{ "detail": "human-readable message" }`.
- Face encodings stored in the DB as JSON arrays (list of floats). Load them as `numpy` arrays before comparison.
- Never store raw student photos permanently on the server — only the computed face encodings. Photos are processed in memory and discarded.
- Frontend API calls must all go through `src/api/client.js` — no inline `fetch()` calls in components.
- React components must use functional components with hooks only — no class components.
- All timestamps stored and returned in UTC. Frontend converts to local time for display.

---

## Security Notes

- Passwords must be hashed with `bcrypt` (via `passlib`) — never store plaintext.
- JWT tokens must be validated on every protected route.
- Face encodings are biometric data — treat them as sensitive. Do not log them. Do not expose them via API responses.
- CORS must be restricted to known frontend origins only (set via `CORS_ORIGINS` env var).

---

## What NOT to Build (v1 Scope)

- No student login (Admin and Teacher portals only).
- No photo/file upload for registration — only live camera capture.
- No timetable conflict detection.
- No ERP/LMS integration.
- No multi-camera support.
- No offline/sync mode.

Do not add any feature not listed in this file, even if it seems helpful.