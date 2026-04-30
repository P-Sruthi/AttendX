"""
routes/attendance_routes.py  –  Attendance Marking & Reports
Decision: geo_valid AND face_valid → attendance marked
"""

from flask import Blueprint, request, jsonify, session
from database import get_db
from utils.face_utils import match_face
from utils.geo_utils import is_inside_geofence
from utils.qr_utils import validate_qr_token

attendance_bp = Blueprint('attendance', __name__)


@attendance_bp.route('/mark', methods=['POST'])
def mark_attendance():
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        student_id = data.get('student_id')
        latitude   = data.get('latitude')
        longitude  = data.get('longitude')
        face_image = data.get('face_image')
        qr_payload = data.get('qr_payload')

        if not all([session_id, student_id, latitude, longitude, face_image]):
            return jsonify({"error": "session_id, student_id, latitude, longitude, face_image required"}), 400

        conn = get_db()

        sess = conn.execute("""
            SELECT s.*, c.latitude AS cls_lat, c.longitude AS cls_lon, c.radius_m
            FROM sessions s JOIN classrooms c ON s.classroom_id=c.id
            WHERE s.id=? AND s.ended_at IS NULL
        """, (session_id,)).fetchone()
        if not sess:
            conn.close()
            return jsonify({"error": "Session not found or already ended"}), 404

        student = conn.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
        if not student:
            conn.close()
            return jsonify({"error": "Student not found"}), 404
        if not student['face_embedding']:
            conn.close()
            return jsonify({"error": "No face data enrolled for this student"}), 422

        existing = conn.execute(
            "SELECT id FROM attendance WHERE session_id=? AND student_id=?",
            (session_id, student_id)
        ).fetchone()
        if existing:
            conn.close()
            return jsonify({"error": "Attendance already marked for this session"}), 409

        # ── Geo check ──────────────────────────────────────────────
        geo_result = is_inside_geofence(
            float(latitude), float(longitude),
            float(sess['cls_lat']), float(sess['cls_lon']), float(sess['radius_m'])
        )
        geo_valid = geo_result['valid']

        # ── Face check ─────────────────────────────────────────────
        face_result = match_face(face_image, student['face_embedding'])
        face_valid  = face_result['matched']
        similarity  = face_result['similarity']

        # ── QR check (optional) ────────────────────────────────────
        qr_valid = False
        qr_reason = "QR not provided"
        if qr_payload and sess['qr_token']:
            qr_check  = validate_qr_token(qr_payload, sess['qr_token'], sess['qr_expires_at'])
            qr_valid  = qr_check['valid']
            qr_reason = qr_check['reason']

        checks = {
            "geo":  {"valid": geo_valid,  "distance": geo_result['distance'], "radius": geo_result['radius']},
            "face": {"valid": face_valid, "similarity": similarity, "error": face_result.get('error')},
            "qr":   {"valid": qr_valid,   "reason": qr_reason}
        }

        # ── Decision ───────────────────────────────────────────────
        if not (geo_valid and face_valid):
            reasons = []
            if not geo_valid:
                reasons.append(f"Outside geo-fence ({geo_result['distance']}m away, limit {geo_result['radius']}m)")
            if not face_valid:
                reasons.append(face_result.get('error') or f"Face similarity {similarity:.2f} below threshold")
            conn.close()
            return jsonify({"success": False, "attendance_marked": False,
                            "reason": "; ".join(reasons), "checks": checks})

        conn.execute("""
            INSERT INTO attendance
            (session_id,student_id,geo_valid,face_valid,qr_valid,face_similarity,latitude,longitude)
            VALUES (?,?,?,?,?,?,?,?)
        """, (session_id, student_id,
              int(geo_valid), int(face_valid), int(qr_valid),
              similarity, float(latitude), float(longitude)))
        conn.commit(); conn.close()
        
        return jsonify({"success": True, "attendance_marked": True,
                        "message": "Attendance marked successfully!", "checks": checks})
    except Exception as e:
        import traceback
        err_msg = traceback.format_exc()
        if 'conn' in locals():
            try:
                conn.close()
            except: pass
        return jsonify({"error": "CRASH: " + str(e), "trace": err_msg}), 500


@attendance_bp.route('/active_sessions', methods=['GET'])
def active_sessions():
    student_id = session.get('ref_id')
    if not student_id or session.get('role') != 'student':
        return jsonify({"error": "Not authenticated as student"}), 401
    
    conn = get_db()
    
    # Get student's branch, sem, section
    student = conn.execute("SELECT branch, sem, section FROM students WHERE id=?", (student_id,)).fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404
        
    branch = student['branch']
    sem = student['sem']
    section = student['section']
    
    # Find all distinct subjects this student has in their timetable
    subjects = conn.execute("""
        SELECT DISTINCT subject FROM timetable 
        WHERE branch=? AND sem=? AND section=?
    """, (branch, sem, section)).fetchall()
    
    subject_list = [s['subject'] for s in subjects]
    
    if not subject_list:
        conn.close()
        return jsonify([])
        
    # Build query dynamically based on number of subjects
    placeholders = ','.join(['?'] * len(subject_list))
    query = f"""
        SELECT s.id, s.subject, c.name AS classroom_name, c.radius_m, 
               c.latitude, c.longitude, f.name AS faculty_name
        FROM sessions s 
        JOIN classrooms c ON s.classroom_id=c.id
        LEFT JOIN faculty f ON s.faculty_id=f.id
        WHERE s.ended_at IS NULL AND s.subject IN ({placeholders})
    """
    
    active = conn.execute(query, subject_list).fetchall()
    conn.close()
    
    return jsonify([dict(r) for r in active])


@attendance_bp.route('/my', methods=['GET'])
def my_attendance():
    student_id = session.get('ref_id')
    if not student_id or session.get('role') != 'student':
        return jsonify({"error": "Not authenticated as student"}), 401
    conn = get_db()
    rows = conn.execute("""
        SELECT a.*, s.subject, c.name AS classroom_name,
               COALESCE(f.name,'—') AS faculty_name, s.started_at AS session_date
        FROM attendance a
        JOIN sessions s ON a.session_id=s.id
        JOIN classrooms c ON s.classroom_id=c.id
        LEFT JOIN faculty f ON s.faculty_id=f.id
        WHERE a.student_id=?
        ORDER BY a.marked_at DESC
    """, (student_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@attendance_bp.route('/session/<int:session_id>', methods=['GET'])
def session_attendance(session_id):
    if session.get('role') not in ('admin', 'faculty'):
        return jsonify({"error": "Access denied"}), 403
    conn = get_db()
    rows = conn.execute("""
        SELECT a.*, st.name AS student_name, st.roll_number
        FROM attendance a JOIN students st ON a.student_id=st.id
        WHERE a.session_id=? ORDER BY a.marked_at
    """, (session_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@attendance_bp.route('/report', methods=['GET'])
def attendance_report():
    if session.get('role') != 'admin':
        return jsonify({"error": "Admin access required"}), 403
    conn = get_db()
    rows = conn.execute("""
        SELECT a.id, st.name, st.roll_number, s.subject,
               c.name AS classroom, COALESCE(f.name,'—') AS faculty_name,
               a.geo_valid, a.face_valid, a.qr_valid, a.face_similarity, a.marked_at
        FROM attendance a
        JOIN students st ON a.student_id=st.id
        JOIN sessions s  ON a.session_id=s.id
        JOIN classrooms c ON s.classroom_id=c.id
        LEFT JOIN faculty f ON s.faculty_id=f.id
        ORDER BY a.marked_at DESC
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
