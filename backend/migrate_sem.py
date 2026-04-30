import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'faculty_attendance.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    try:
        c.execute("ALTER TABLE students ADD COLUMN sem INTEGER")
        print("Added sem column to students")
    except sqlite3.OperationalError as e:
        print(f"Skipping students.sem: {e}")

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
    print("Created timetable table")

    conn.commit()
    conn.close()
    print("Migration complete.")

if __name__ == '__main__':
    migrate()
