# Smart Attendance System
## Geo-Fencing + AI Facial Recognition + QR Code

A full-stack web application for automated attendance marking using three verification layers:
- **Geo-Fencing** (mandatory) — Haversine GPS boundary check
- **Facial Recognition** (mandatory) — Haar Cascade + LBP histogram embeddings
- **QR Code** (optional) — Session-scoped, time-limited tokens

---

## Folder Structure

```
smart_attendance/
├── backend/
│   ├── app.py                    # Flask application factory + entry point
│   ├── database.py               # SQLite schema + init_db()
│   ├── attendance.db             # Auto-created on first run
│   ├── routes/
│   │   ├── auth_routes.py        # POST /api/auth/login|logout, GET /me
│   │   ├── admin_routes.py       # Classrooms, Sessions, Dashboard
│   │   ├── student_routes.py     # Add student, enroll face, list
│   │   ├── attendance_routes.py  # Mark attendance, reports
│   │   └── qr_routes.py          # Generate / validate QR codes
│   └── utils/
│       ├── face_utils.py         # Haar Cascade + LBP face pipeline
│       ├── geo_utils.py          # Haversine geo-fence check
│       └── qr_utils.py           # QR generation + validation
├── frontend/
│   ├── templates/
│   │   ├── index.html            # Login page
│   │   ├── admin.html            # Admin dashboard SPA
│   │   └── student.html          # Student portal SPA
│   └── static/
│       ├── css/
│       │   ├── main.css          # Design system (dark futuristic theme)
│       │   ├── admin.css         # Admin-specific styles
│       │   └── student.css       # Student-specific styles
│       └── js/
│           ├── login.js          # Login form handler
│           ├── admin.js          # Admin portal logic
│           └── student.js        # Student portal logic (webcam + QR)
└── requirements.txt
```

---

## Setup Instructions

### Prerequisites
- Python 3.10+
- pip
- A modern browser with camera/GPS access (Chrome recommended)

---

### Step 1 — Clone / Download

```bash
# If using git:
git clone <repo-url> smart_attendance
cd smart_attendance

# Or just unzip the project folder and cd into it.
```

---

### Step 2 — Create a Virtual Environment (Recommended)

```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# macOS / Linux:
source venv/bin/activate
```

---

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note on OpenCV:** The `opencv-python` package bundles the Haar Cascade XML files.
> No additional model downloads are needed.

---

### Step 4 — Run the Server

```bash
cd backend
python app.py
```

You should see:

```
==========================================================
  Smart Attendance System  →  http://localhost:5000
  Default login: admin / admin123
==========================================================
[DB] Default admin created  →  username: admin | password: admin123
[DB] Database ready at: .../backend/attendance.db
```

---

### Step 5 — Open in Browser

Navigate to **http://localhost:5000**

> Use **Chrome** or **Edge** for best webcam + geolocation support.
> Safari may restrict camera access on non-HTTPS connections.

---

## How to Use

### Admin Workflow

1. **Login** as `admin` / `admin123`
2. **Classrooms tab** → Add a classroom with GPS coordinates and radius
   - Click *"📍 Use My Current Location"* to auto-fill coordinates
   - Start with a large radius (e.g. 500m) for testing
3. **Students tab** → Add students (name, roll number, password)
4. **Students tab → Enroll Face** → Enter Student ID, start camera, capture face
5. **Sessions & QR tab** → Create a session (choose classroom + subject)
   - Note the **Session ID** — share it with students
   - Click **QR** to generate a scannable QR code (optional)

### Student Workflow

1. **Login** with roll number and password set by admin
2. **Mark Attendance tab**
   - **Step 1:** Enter the Session ID given by the teacher → *Load Session*
   - **Step 2:** Click *Get Location* → allow browser location access
   - **Step 3:** Click *Start Camera* → *Capture Face*
   - **Step 4 (optional):** Scan the session QR code
   - Click **Mark Attendance**
3. **My Records tab** — view all past attendance

---

## Decision Logic

```
IF  (geo_valid == True)  AND  (face_valid == True)
THEN  attendance = MARKED ✓

QR code is a bonus factor only — geo + face are always required.
```

---

## Facial Recognition Pipeline

```
Webcam image (base64)
    │
    ▼
decode_image()          — base64 → BGR numpy array
    │
    ▼
detect_face()           — Haar Cascade detection → largest face crop
    │
    ▼
extract_embedding()     — LBP histogram (256-dim, L2-normalised)
    │
    ▼
cosine_similarity()     — compare with stored embedding
    │
    ▼
similarity ≥ 0.75 ?     — MATCH / NO MATCH
```

### Tuning Sensitivity
Edit `backend/utils/face_utils.py`:
```python
FACE_SIMILARITY_THRESHOLD = 0.75   # Lower = more permissive, Higher = stricter
```

---

## Geo-Fence Logic

Uses the **Haversine formula** to compute great-circle distance between two GPS coordinates.

```python
# backend/utils/geo_utils.py
distance = haversine_distance(student_lat, student_lon, classroom_lat, classroom_lon)
valid = distance <= radius_m
```

---

## Default Credentials

| Role    | Username    | Password   |
|---------|-------------|------------|
| Admin   | `admin`     | `admin123` |
| Student | `roll_number` | `pass1234` (set by admin) |

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Current user |
| POST | `/api/students/add` | Add student (admin) |
| POST | `/api/students/enroll-face` | Store face embedding (admin) |
| GET | `/api/students/list` | List students (admin) |
| DELETE | `/api/students/<id>` | Delete student (admin) |
| POST | `/api/admin/classrooms` | Create classroom |
| GET | `/api/admin/classrooms` | List classrooms |
| DELETE | `/api/admin/classrooms/<id>` | Delete classroom |
| POST | `/api/admin/sessions` | Create session |
| GET | `/api/admin/sessions` | List sessions |
| PUT | `/api/admin/sessions/<id>/end` | End session |
| GET | `/api/admin/dashboard` | Dashboard stats |
| POST | `/api/qr/generate/<session_id>` | Generate QR code |
| GET | `/api/qr/session/<id>` | Session info |
| POST | `/api/attendance/mark` | Mark attendance (multi-factor) |
| GET | `/api/attendance/my` | Student's own records |
| GET | `/api/attendance/session/<id>` | Session records (admin) |
| GET | `/api/attendance/report` | Full report (admin) |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Camera not working | Use Chrome/Edge; serve over HTTPS in production |
| Location denied | Allow location in browser settings |
| Face not detected | Ensure good lighting; face the camera directly |
| Low similarity score | Re-enroll face with better lighting |
| Module not found | Activate virtual environment; re-run `pip install -r requirements.txt` |
| Port 5000 in use | `python app.py` uses port 5000; kill other processes or change port |

---

## Production Notes

- Change `SECRET_KEY` to a strong random string via environment variable
- Serve over **HTTPS** (required for camera + GPS in production browsers)
- Use **gunicorn** or **uvicorn** instead of Flask's dev server
- Back up `attendance.db` regularly

```bash
# Production run example:
pip install gunicorn
cd backend
gunicorn -w 2 -b 0.0.0.0:5000 "app:create_app()"
```
