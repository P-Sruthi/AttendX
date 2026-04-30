import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'faculty_attendance.db')

timetable_data = [
    # Mon
    ('CSE', 6, '1', 'Mon', 1, 'CD Lab', 'Lab-2', 'B1'),
    ('CSE', 6, '1', 'Mon', 1, 'AIML Lab', 'Lab-3', 'B2'),
    ('CSE', 6, '1', 'Mon', 1, 'Mini Project', 'Lab-1', 'B3'),
    ('CSE', 6, '1', 'Mon', 2, 'CD Lab', 'Lab-2', 'B1'),
    ('CSE', 6, '1', 'Mon', 2, 'AIML Lab', 'Lab-3', 'B2'),
    ('CSE', 6, '1', 'Mon', 2, 'Mini Project', 'Lab-1', 'B3'),
    ('CSE', 6, '1', 'Mon', 3, 'EEA', '', ''),
    ('CSE', 6, '1', 'Mon', 4, 'PE-III', '', ''),
    ('CSE', 6, '1', 'Mon', 5, 'CD', '', ''),
    ('CSE', 6, '1', 'Mon', 6, 'Mentoring', '', ''),
    
    # Tue
    ('CSE', 6, '1', 'Tue', 1, 'PME', '', ''),
    ('CSE', 6, '1', 'Tue', 2, 'EEA', '', ''),
    ('CSE', 6, '1', 'Tue', 3, 'PE-II', 'A-303', ''),
    ('CSE', 6, '1', 'Tue', 4, 'AIML', '', ''),
    ('CSE', 6, '1', 'Tue', 5, 'CD Lab', 'Lab-2', 'B2'),
    ('CSE', 6, '1', 'Tue', 5, 'AIML Lab', 'Lab-3', 'B3'),
    ('CSE', 6, '1', 'Tue', 5, 'Mini Project', 'Lab-1', 'B1'),
    ('CSE', 6, '1', 'Tue', 6, 'CD Lab', 'Lab-2', 'B2'),
    ('CSE', 6, '1', 'Tue', 6, 'AIML Lab', 'Lab-3', 'B3'),
    ('CSE', 6, '1', 'Tue', 6, 'Mini Project', 'Lab-1', 'B1'),
    
    # Wed
    ('CSE', 6, '1', 'Wed', 1, 'AIML', '', ''),
    ('CSE', 6, '1', 'Wed', 2, 'FDT', '', ''),
    ('CSE', 6, '1', 'Wed', 3, 'PE-II', 'A-303', ''),
    ('CSE', 6, '1', 'Wed', 4, 'EEA', '', ''),
    ('CSE', 6, '1', 'Wed', 5, 'CD', '', ''),
    
    # Thu
    ('CSE', 6, '1', 'Thu', 1, 'CD Lab', 'Lab-2', 'B3'),
    ('CSE', 6, '1', 'Thu', 1, 'AIML Lab', 'Lab-3', 'B1'),
    ('CSE', 6, '1', 'Thu', 1, 'Mini Project', 'Lab-1', 'B2'),
    ('CSE', 6, '1', 'Thu', 2, 'CD Lab', 'Lab-2', 'B3'),
    ('CSE', 6, '1', 'Thu', 2, 'AIML Lab', 'Lab-3', 'B1'),
    ('CSE', 6, '1', 'Thu', 2, 'Mini Project', 'Lab-1', 'B2'),
    ('CSE', 6, '1', 'Thu', 3, 'PE-III', '', ''),
    ('CSE', 6, '1', 'Thu', 4, 'CD', '', ''),
    ('CSE', 6, '1', 'Thu', 5, 'AIML (T)', '', ''),
    
    # Fri
    ('CSE', 6, '1', 'Fri', 1, 'PE-III', '', ''),
    ('CSE', 6, '1', 'Fri', 2, 'Mini Project', 'Lab-1,2,3', ''),
    ('CSE', 6, '1', 'Fri', 3, 'Mini Project', 'Lab-1,2,3', ''),
    ('CSE', 6, '1', 'Fri', 4, 'PE-II', 'Lab-4', ''),
    ('CSE', 6, '1', 'Fri', 5, 'AIML', '', ''),
    ('CSE', 6, '1', 'Fri', 6, 'FDT', '', ''),
]

def seed():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Clear existing
    c.execute("DELETE FROM timetable")
    
    c.executemany("""
        INSERT INTO timetable (branch, sem, section, day_of_week, period, subject, room, batch)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, timetable_data)
    
    conn.commit()
    conn.close()
    print("Timetable seeded successfully.")

if __name__ == '__main__':
    seed()
