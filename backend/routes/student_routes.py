"""
routes/student_routes.py  –  Student Management
POST /api/students/add
POST /api/students/enroll-face
GET  /api/students/list
GET  /api/students/<id>
DELETE /api/students/<id>
"""

from flask import Blueprint, request, jsonify, session
import bcrypt
from database import get_db
from utils.face_utils import process_face_image, embedding_to_json

student_bp = Blueprint('students', __name__)


def require_admin():
    if session.get('role') not in ('admin', 'branch_admin'):
        return jsonify({"error": "Admin access required"}), 403
    return None


@student_bp.route('/add', methods=['POST'])
def add_student():
    err = require_admin()
    if err: return err

    data        = request.get_json()
    name        = data.get('name','').strip()
    roll_number = data.get('roll_number','').strip()
    email       = data.get('email','').strip()
    
    if session.get('role') == 'branch_admin':
        branch = session.get('branch')
    else:
        branch = data.get('branch','').strip()
        
    sem         = data.get('sem', 1)
    section     = data.get('section','').strip()
    password    = data.get('password','pass1234').strip()

    if not name or not roll_number:
        return jsonify({"error": "name and roll_number required"}), 400

    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO students (name,roll_number,email,branch,sem,section) VALUES (?,?,?,?,?,?)",
            (name, roll_number, email, branch, sem, section)
        )
        student_id = cur.lastrowid
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        conn.execute(
            "INSERT INTO users (username,password,role,ref_id) VALUES (?,?,'student',?)",
            (roll_number, hashed, student_id)
        )
        conn.commit()
    except Exception as e:
        conn.rollback(); conn.close()
        if 'UNIQUE' in str(e):
            return jsonify({"error": "Roll number already exists"}), 409
        return jsonify({"error": str(e)}), 500

    conn.close()
    return jsonify({
        "message": "Student added", "student_id": student_id,
        "username": roll_number, "password": password
    }), 201


@student_bp.route('/enroll-face', methods=['POST'])
def enroll_face():
    err = require_admin()
    if err: return err

    data       = request.get_json()
    student_id = data.get('student_id')
    b64_image  = data.get('image')

    if not student_id or not b64_image:
        return jsonify({"error": "student_id and image required"}), 400

    result = process_face_image(b64_image)
    if not result['success']:
        return jsonify({"error": result['error']}), 422

    conn = get_db()
    conn.execute("UPDATE students SET face_embedding=? WHERE id=?",
                 (embedding_to_json(result['embedding']), student_id))
    conn.commit(); conn.close()
    return jsonify({"message": "Face enrolled successfully"})


@student_bp.route('/list', methods=['GET'])
def list_students():
    if session.get('role') not in ('admin', 'faculty', 'branch_admin'):
        return jsonify({"error": "Access denied"}), 403
    conn = get_db()
    
    query = """
        SELECT id, name, roll_number, email, branch, sem, section,
               CASE WHEN face_embedding IS NOT NULL THEN 1 ELSE 0 END AS face_enrolled,
               created_at FROM students
    """
    params = []
    
    if session.get('role') == 'branch_admin':
        query += " WHERE branch = ?"
        params.append(session.get('branch'))
    
    query += " ORDER BY name"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@student_bp.route('/<int:student_id>', methods=['GET'])
def get_student(student_id):
    conn = get_db()
    row = conn.execute("""
        SELECT id, name, roll_number, email, branch, sem, section,
               CASE WHEN face_embedding IS NOT NULL THEN 1 ELSE 0 END AS face_enrolled,
               created_at FROM students WHERE id=?
    """, (student_id,)).fetchone()
    conn.close()
    if not row: return jsonify({"error": "Student not found"}), 404
    return jsonify(dict(row))


@student_bp.route('/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    err = require_admin()
    if err: return err
    conn = get_db()
    try:
        # Delete related attendance records first to avoid foreign key errors
        conn.execute("DELETE FROM attendance WHERE student_id=?", (student_id,))
        # Delete user login
        conn.execute("DELETE FROM users WHERE ref_id=? AND role='student'", (student_id,))
        # Delete student record
        conn.execute("DELETE FROM students WHERE id=?", (student_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 500
        
    conn.close()
    return jsonify({"message": "Student deleted"})
