"""
routes/admin_routes.py  –  Admin Management Endpoints
======================================================
Classrooms, Sessions (all), Dashboard, Faculty management.
"""

from flask import Blueprint, request, jsonify, session as flask_session
from database import get_db
import bcrypt

admin_bp = Blueprint('admin', __name__)


def require_admin():
    if flask_session.get('role') not in ('admin', 'branch_admin'):
        return jsonify({"error": "Admin access required"}), 403
    return None

def require_main_admin():
    if flask_session.get('role') != 'admin':
        return jsonify({"error": "Main admin access required"}), 403
    return None


# ── Classrooms ─────────────────────────────────────────────────────────────────

@admin_bp.route('/classrooms', methods=['POST'])
def create_classroom():
    err = require_main_admin()
    if err: return err
    data      = request.get_json()
    name      = data.get('name','').strip()
    latitude  = data.get('latitude')
    longitude = data.get('longitude')
    radius_m  = data.get('radius_m', 50)
    if not name or latitude is None or longitude is None:
        return jsonify({"error": "name, latitude, longitude required"}), 400
    conn = get_db()
    cur  = conn.execute(
        "INSERT INTO classrooms (name,latitude,longitude,radius_m) VALUES (?,?,?,?)",
        (name, float(latitude), float(longitude), float(radius_m))
    )
    conn.commit()
    cls_id = cur.lastrowid
    conn.close()
    return jsonify({"message": "Classroom created", "id": cls_id}), 201


@admin_bp.route('/classrooms', methods=['GET'])
def list_classrooms():
    err = require_admin()
    if err: return err
    conn = get_db()
    rows = conn.execute("SELECT * FROM classrooms ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@admin_bp.route('/classrooms/<int:cls_id>', methods=['DELETE'])
def delete_classroom(cls_id):
    err = require_main_admin()
    if err: return err
    conn = get_db()
    conn.execute("DELETE FROM classrooms WHERE id=?", (cls_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Classroom deleted"})

# ── Branch Admin Management ────────────────────────────────────────────────────

@admin_bp.route('/branch-admins', methods=['POST'])
def create_branch_admin():
    err = require_main_admin()
    if err: return err
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    branch   = data.get('branch', '').strip()

    if not username or not password or not branch:
        return jsonify({"error": "username, password, branch required"}), 400

    conn = get_db()
    try:
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        conn.execute(
            "INSERT INTO users (username,password,role,branch) VALUES (?,?,'branch_admin',?)",
            (username, hashed, branch)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        if 'UNIQUE' in str(e):
            return jsonify({"error": "Username already exists"}), 409
        return jsonify({"error": str(e)}), 500
    conn.close()
    return jsonify({"message": "Branch admin created"}), 201

@admin_bp.route('/branch-admins', methods=['GET'])
def list_branch_admins():
    err = require_main_admin()
    if err: return err
    conn = get_db()
    rows = conn.execute("SELECT id, username, branch, created_at FROM users WHERE role='branch_admin' ORDER BY branch").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ── Faculty Management ─────────────────────────────────────────────────────────

@admin_bp.route('/faculty', methods=['POST'])
def add_faculty():
    err = require_admin()
    if err: return err

    data       = request.get_json()
    name       = data.get('name','').strip()
    email      = data.get('email','').strip()
    
    # If branch_admin, force department to their branch
    if flask_session.get('role') == 'branch_admin':
        department = flask_session.get('branch')
    else:
        department = data.get('department','').strip()
        
    password   = data.get('password','faculty123').strip()
    username   = data.get('username','').strip()

    if not name or not username:
        return jsonify({"error": "name and username are required"}), 400

    conn = get_db()
    try:
        # Insert faculty profile
        cur = conn.execute(
            "INSERT INTO faculty (name,email,department) VALUES (?,?,?)",
            (name, email, department)
        )
        faculty_id = cur.lastrowid

        # Create login
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        conn.execute(
            "INSERT INTO users (username,password,role,ref_id) VALUES (?,?,'faculty',?)",
            (username, hashed, faculty_id)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        if 'UNIQUE' in str(e):
            return jsonify({"error": "Username already exists"}), 409
        return jsonify({"error": str(e)}), 500

    conn.close()
    return jsonify({
        "message":    "Faculty added",
        "faculty_id": faculty_id,
        "username":   username,
        "password":   password
    }), 201


@admin_bp.route('/faculty', methods=['GET'])
def list_faculty():
    err = require_admin()
    if err: return err
    conn = get_db()
    
    query = """
        SELECT f.*, u.username
        FROM faculty f
        LEFT JOIN users u ON u.ref_id=f.id AND u.role='faculty'
    """
    params = []
    
    if flask_session.get('role') == 'branch_admin':
        query += " WHERE f.department = ?"
        params.append(flask_session.get('branch'))
        
    query += " ORDER BY f.name"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@admin_bp.route('/faculty/<int:fac_id>', methods=['DELETE'])
def delete_faculty(fac_id):
    err = require_main_admin()
    if err: return err
    conn = get_db()
    conn.execute("DELETE FROM users WHERE ref_id=? AND role='faculty'", (fac_id,))
    conn.execute("DELETE FROM faculty WHERE id=?", (fac_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Faculty deleted"})


# ── Sessions (admin sees all) ──────────────────────────────────────────────────

@admin_bp.route('/sessions', methods=['POST'])
def create_session():
    err = require_admin()
    if err: return err
    data         = request.get_json()
    classroom_id = data.get('classroom_id')
    subject      = data.get('subject','').strip()
    faculty_id   = data.get('faculty_id')
    if not classroom_id or not subject:
        return jsonify({"error": "classroom_id and subject required"}), 400
    conn = get_db()
    cur  = conn.execute(
        "INSERT INTO sessions (classroom_id,faculty_id,subject) VALUES (?,?,?)",
        (int(classroom_id), faculty_id, subject)
    )
    conn.commit()
    sess_id = cur.lastrowid
    conn.close()
    return jsonify({"message": "Session created", "session_id": sess_id}), 201


@admin_bp.route('/sessions', methods=['GET'])
def list_sessions():
    err = require_admin()
    if err: return err
    conn = get_db()
    
    query = """
        SELECT s.*, c.name AS classroom_name,
               COALESCE(f.name,'—') AS faculty_name,
               (SELECT COUNT(*) FROM attendance a WHERE a.session_id=s.id) AS attendance_count
        FROM sessions s
        JOIN classrooms c ON s.classroom_id=c.id
        LEFT JOIN faculty f ON s.faculty_id=f.id
    """
    params = []
    
    if flask_session.get('role') == 'branch_admin':
        query += " WHERE f.department = ?"
        params.append(flask_session.get('branch'))
        
    query += " ORDER BY s.started_at DESC"
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@admin_bp.route('/sessions/<int:sess_id>/end', methods=['PUT'])
def end_session(sess_id):
    err = require_admin()
    if err: return err
    conn = get_db()
    conn.execute("UPDATE sessions SET ended_at=datetime('now') WHERE id=?", (sess_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Session ended"})


# ── Dashboard ──────────────────────────────────────────────────────────────────

@admin_bp.route('/dashboard', methods=['GET'])
def dashboard():
    err = require_admin()
    if err: return err
    conn = get_db()
    
    role = flask_session.get('role')
    branch = flask_session.get('branch')
    
    if role == 'branch_admin':
        total_students   = conn.execute("SELECT COUNT(*) FROM students WHERE branch=?", (branch,)).fetchone()[0]
        total_faculty    = conn.execute("SELECT COUNT(*) FROM faculty WHERE department=?", (branch,)).fetchone()[0]
        total_sessions   = conn.execute("SELECT COUNT(*) FROM sessions s JOIN faculty f ON s.faculty_id=f.id WHERE f.department=?", (branch,)).fetchone()[0]
        active_sessions  = conn.execute("SELECT COUNT(*) FROM sessions s JOIN faculty f ON s.faculty_id=f.id WHERE s.ended_at IS NULL AND f.department=?", (branch,)).fetchone()[0]
        total_attendance = conn.execute("SELECT COUNT(*) FROM attendance a JOIN students st ON a.student_id=st.id WHERE st.branch=?", (branch,)).fetchone()[0]

        recent = conn.execute("""
            SELECT a.marked_at, st.name, st.roll_number, s.subject,
                   COALESCE(f.name,'—') AS faculty_name,
                   a.geo_valid, a.face_valid, a.qr_valid, a.face_similarity
            FROM attendance a
            JOIN students st ON a.student_id=st.id
            JOIN sessions s  ON a.session_id=s.id
            LEFT JOIN faculty f ON s.faculty_id=f.id
            WHERE st.branch=?
            ORDER BY a.marked_at DESC LIMIT 10
        """, (branch,)).fetchall()
    else:
        total_students   = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        total_faculty    = conn.execute("SELECT COUNT(*) FROM faculty").fetchone()[0]
        total_sessions   = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        active_sessions  = conn.execute("SELECT COUNT(*) FROM sessions WHERE ended_at IS NULL").fetchone()[0]
        total_attendance = conn.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]

        recent = conn.execute("""
            SELECT a.marked_at, st.name, st.roll_number, s.subject,
                   COALESCE(f.name,'—') AS faculty_name,
                   a.geo_valid, a.face_valid, a.qr_valid, a.face_similarity
            FROM attendance a
            JOIN students st ON a.student_id=st.id
            JOIN sessions s  ON a.session_id=s.id
            LEFT JOIN faculty f ON s.faculty_id=f.id
            ORDER BY a.marked_at DESC LIMIT 10
        """).fetchall()
    conn.close()

    return jsonify({
        "total_students":    total_students,
        "total_faculty":     total_faculty,
        "total_sessions":    total_sessions,
        "active_sessions":   active_sessions,
        "total_attendance":  total_attendance,
        "recent_attendance": [dict(r) for r in recent]
    })
