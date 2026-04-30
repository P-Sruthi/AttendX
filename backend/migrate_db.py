import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'faculty_attendance.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    try:
        c.execute("ALTER TABLE users ADD COLUMN branch TEXT")
        print("Added branch column to users")
    except sqlite3.OperationalError as e:
        print(f"Skipping users.branch: {e}")

    try:
        c.execute("ALTER TABLE students ADD COLUMN branch TEXT")
        print("Added branch column to students")
    except sqlite3.OperationalError as e:
        print(f"Skipping students.branch: {e}")

    try:
        c.execute("ALTER TABLE students ADD COLUMN section TEXT")
        print("Added section column to students")
    except sqlite3.OperationalError as e:
        print(f"Skipping students.section: {e}")

    conn.commit()
    conn.close()
    print("Migration complete.")

if __name__ == '__main__':
    migrate()
