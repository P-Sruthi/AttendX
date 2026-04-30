from flask import Blueprint, request, jsonify, session
from database import get_db

timetable_bp = Blueprint('timetable', __name__)

@timetable_bp.route('/student', methods=['GET'])
def get_student_timetable():
    if session.get('role') != 'student':
        return jsonify({"error": "Access denied"}), 403
    
    student_id = session.get('ref_id')
    
    conn = get_db()
    # Get student's branch, sem, section
    student = conn.execute("SELECT branch, sem, section FROM students WHERE id=?", (student_id,)).fetchone()
    
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404
        
    branch = student['branch']
    sem = student['sem']
    section = student['section']
    
    # Get timetable
    rows = conn.execute("""
        SELECT day_of_week, period, subject, room, batch
        FROM timetable
        WHERE branch=? AND sem=? AND section=?
        ORDER BY
            CASE day_of_week
                WHEN 'Mon' THEN 1
                WHEN 'Tue' THEN 2
                WHEN 'Wed' THEN 3
                WHEN 'Thu' THEN 4
                WHEN 'Fri' THEN 5
                ELSE 6
            END,
            period
    """, (branch, sem, section)).fetchall()
    
    conn.close()
    
    return jsonify([dict(r) for r in rows])

@timetable_bp.route('/faculty', methods=['GET'])
def get_faculty_timetable():
    if session.get('role') != 'faculty':
        return jsonify({"error": "Access denied"}), 403
        
    faculty_id = session.get('ref_id')
    conn = get_db()
    
    rows = conn.execute("""
        SELECT branch, sem, section, day_of_week, period, subject, room, batch
        FROM timetable
        WHERE faculty_id = ?
        ORDER BY
            CASE day_of_week
                WHEN 'Mon' THEN 1
                WHEN 'Tue' THEN 2
                WHEN 'Wed' THEN 3
                WHEN 'Thu' THEN 4
                WHEN 'Fri' THEN 5
                ELSE 6
            END,
            period
    """, (faculty_id,)).fetchall()
    
    conn.close()
    return jsonify([dict(r) for r in rows])


# ── Admin Timetable Management ──────────────────────────────────────────────────

@timetable_bp.route('/manage', methods=['POST'])
def add_timetable_slot():
    if session.get('role') not in ('admin', 'branch_admin'):
        return jsonify({"error": "Admin access required"}), 403
        
    data = request.get_json()
    branch = data.get('branch', '').strip()
    sem = data.get('sem')
    section = data.get('section', '').strip()
    day_of_week = data.get('day_of_week', '').strip()
    period = data.get('period')
    subject = data.get('subject', '').strip()
    room = data.get('room', '').strip()
    batch = data.get('batch', '').strip()
    faculty_id = data.get('faculty_id')
    
    # Branch admin can only add slots for their own branch
    if session.get('role') == 'branch_admin':
        branch = session.get('branch')
        
    if not all([branch, sem, section, day_of_week, period, subject, faculty_id]):
        return jsonify({"error": "branch, sem, section, day_of_week, period, subject, faculty_id are required"}), 400
        
    conn = get_db()
    
    # Optional: basic conflict check could go here
    
    cur = conn.execute("""
        INSERT INTO timetable (branch, sem, section, day_of_week, period, subject, room, batch, faculty_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (branch, int(sem), section, day_of_week, int(period), subject, room, batch, int(faculty_id)))
    
    conn.commit()
    slot_id = cur.lastrowid
    conn.close()
    
    return jsonify({"message": "Timetable slot added successfully", "id": slot_id}), 201

@timetable_bp.route('/manage', methods=['GET'])
def list_timetable_slots():
    if session.get('role') not in ('admin', 'branch_admin'):
        return jsonify({"error": "Admin access required"}), 403
        
    conn = get_db()
    query = """
        SELECT t.id, t.branch, t.sem, t.section, t.day_of_week, t.period, 
               t.subject, t.room, t.batch, f.name AS faculty_name
        FROM timetable t
        LEFT JOIN faculty f ON t.faculty_id = f.id
    """
    params = []
    
    if session.get('role') == 'branch_admin':
        query += " WHERE t.branch = ?"
        params.append(session.get('branch'))
        
    query += """
        ORDER BY t.branch, t.sem, t.section,
        CASE t.day_of_week
            WHEN 'Mon' THEN 1 WHEN 'Tue' THEN 2 WHEN 'Wed' THEN 3
            WHEN 'Thu' THEN 4 WHEN 'Fri' THEN 5 ELSE 6
        END, t.period
    """
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@timetable_bp.route('/manage/<int:slot_id>', methods=['DELETE'])
def delete_timetable_slot(slot_id):
    if session.get('role') not in ('admin', 'branch_admin'):
        return jsonify({"error": "Admin access required"}), 403
        
    conn = get_db()
    
    if session.get('role') == 'branch_admin':
        # Ensure they only delete their branch's slot
        slot = conn.execute("SELECT branch FROM timetable WHERE id=?", (slot_id,)).fetchone()
        if not slot or slot['branch'] != session.get('branch'):
            conn.close()
            return jsonify({"error": "Cannot delete slot outside your branch"}), 403
            
    conn.execute("DELETE FROM timetable WHERE id=?", (slot_id,))
    conn.commit()
    conn.close()
    
    return jsonify({"message": "Timetable slot deleted successfully"}), 200
