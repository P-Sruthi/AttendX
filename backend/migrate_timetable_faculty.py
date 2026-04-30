import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'faculty_attendance.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Check if column exists first
    c.execute("PRAGMA table_info(timetable)")
    columns = [col[1] for col in c.fetchall()]
    
    if 'faculty_id' not in columns:
        try:
            c.execute("ALTER TABLE timetable ADD COLUMN faculty_id INTEGER;")
            print("Successfully added faculty_id column to timetable table.")
        except Exception as e:
            print(f"Error adding column: {e}")
    else:
        print("faculty_id column already exists in timetable table.")
        
    conn.commit()
    conn.close()

if __name__ == '__main__':
    migrate()
