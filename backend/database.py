"""
database.py  –  SQLite Database Initialization & Helpers
=========================================================
Tables:
  users       – login credentials (admin / faculty / student)
  faculty     – faculty profile
  students    – student profile + face embedding
  classrooms  – geo-fence definitions
  sessions    – class sessions linked to faculty
  attendance  – attendance records
"""

import sqlite3, os, bcrypt

DB_PATH = os.path.join(os.path.dirname(__file__), 'faculty_attendance.db')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    # ── users ──────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    UNIQUE NOT NULL,
            password    TEXT    NOT NULL,
            role        TEXT    NOT NULL DEFAULT 'student',
            ref_id      INTEGER,          -- FK to students.id / faculty.id
            branch      TEXT,             -- Used for branch_admin scope
            created_at  TEXT    DEFAULT (datetime('now'))
        )
    """)

    # ── faculty ────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS faculty (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            email       TEXT,
            department  TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    # ── students ───────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            roll_number     TEXT UNIQUE NOT NULL,
            email           TEXT,
            branch          TEXT,
            sem             INTEGER,
            section         TEXT,
            face_embedding  BLOB,
            face_image_path TEXT,
            created_at      TEXT DEFAULT (datetime('now'))
        )
    """)

    # ── timetable ──────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            branch          TEXT NOT NULL,
            sem             INTEGER NOT NULL,
            section         TEXT NOT NULL,
            day_of_week     TEXT NOT NULL,
            period          INTEGER NOT NULL,
            subject         TEXT NOT NULL,
            room            TEXT,
            batch           TEXT
        )
    """)

    # ── classrooms ─────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS classrooms (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            latitude    REAL NOT NULL,
            longitude   REAL NOT NULL,
            radius_m    REAL NOT NULL DEFAULT 50,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    # ── sessions ───────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id    INTEGER NOT NULL REFERENCES classrooms(id),
            faculty_id      INTEGER REFERENCES faculty(id),
            subject         TEXT NOT NULL,
            qr_token        TEXT UNIQUE,
            qr_expires_at   TEXT,
            started_at      TEXT DEFAULT (datetime('now')),
            ended_at        TEXT
        )
    """)

    # ── attendance ─────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      INTEGER NOT NULL REFERENCES sessions(id),
            student_id      INTEGER NOT NULL REFERENCES students(id),
            geo_valid       INTEGER NOT NULL DEFAULT 0,
            face_valid      INTEGER NOT NULL DEFAULT 0,
            qr_valid        INTEGER NOT NULL DEFAULT 0,
            face_similarity REAL,
            latitude        REAL,
            longitude       REAL,
            marked_at       TEXT DEFAULT (datetime('now')),
            UNIQUE(session_id, student_id)
        )
    """)

    conn.commit()

    # ── Seed admin ─────────────────────────────────────────────
    existing = c.execute("SELECT id FROM users WHERE username='admin'").fetchone()
    if not existing:
        hashed = bcrypt.hashpw(b'admin123', bcrypt.gensalt()).decode()
        c.execute("INSERT INTO users (username,password,role) VALUES (?,?,'admin')",
                  ('admin', hashed))
        conn.commit()
        print("[DB] Default admin created  →  admin / admin123")

    conn.close()
    print(f"[DB] Database ready: {DB_PATH}")
