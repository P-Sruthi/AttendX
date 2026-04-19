"""
routes/faculty_routes.py  –  Faculty Portal API
=================================================
Faculty can manage their own sessions and view attendance.

POST /api/faculty/sessions            → create session
GET  /api/faculty/sessions            → my sessions
PUT  /api/faculty/sessions/<id>/end   → end session
GET  /api/faculty/sessions/<id>/attendance → session attendance
POST /api/faculty/qr/<session_id>     → generate QR
GET  /api/faculty/profile             → my profile
"""

from flask import Blueprint, request, jsonify, session
from database import get_db
from utils.qr_utils import generate_qr_token

faculty_bp = Blueprint('faculty', __name__)


def require_faculty():
    role = session.get('role')
    if role not in ('faculty', 'admin'):
        return jsonify({"error": "Faculty access required"}), 403
    return None


# ── Profile ────────────────────────────────────────────────────────────────────

@faculty_bp.route('/profile', methods=['GET'])
def get_profile():
    err = require_faculty()
    if err: return err

    faculty_id = session.get('ref_id')
    if not faculty_id:
        return jsonify({"error": "No faculty profile linked"}), 404

    conn = get_db()
    row = conn.execute("SELECT * FROM faculty WHERE id=?", (faculty_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Faculty not found"}), 404
    return jsonify(dict(row))


# ── Sessions ───────────────────────────────────────────────────────────────────

@faculty_bp.route('/sessions', methods=['POST'])
def create_session():
    err = require_faculty()
    if err: return err

    data         = request.get_json()
    classroom_id = data.get('classroom_id')
    subject      = data.get('subject', '').strip()
    faculty_id   = session.get('ref_id')

    if not classroom_id or not subject:
        return jsonify({"error": "classroom_id and subject required"}), 400

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO sessions (classroom_id, faculty_id, subject) VALUES (?,?,?)",
        (int(classroom_id), faculty_id, subject)
    )
    conn.commit()
    sess_id = cur.lastrowid
    conn.close()

    return jsonify({"message": "Session started", "session_id": sess_id}), 201


@faculty_bp.route('/sessions', methods=['GET'])
def list_my_sessions():
    err = require_faculty()
    if err: return err

    faculty_id = session.get('ref_id')
    conn = get_db()

    # Admin sees all; faculty sees only theirs
    if session.get('role') == 'admin':
        rows = conn.execute("""
            SELECT s.*, c.name AS classroom_name,
                   f.name AS faculty_name,
                   (SELECT COUNT(*) FROM attendance a WHERE a.session_id=s.id) AS attendance_count
            FROM sessions s
            JOIN classrooms c ON s.classroom_id=c.id
            LEFT JOIN faculty f ON s.faculty_id=f.id
            ORDER BY s.started_at DESC
        """).fetchall()
    else:
        rows = conn.execute("""
            SELECT s.*, c.name AS classroom_name,
                   (SELECT COUNT(*) FROM attendance a WHERE a.session_id=s.id) AS attendance_count
            FROM sessions s
            JOIN classrooms c ON s.classroom_id=c.id
            WHERE s.faculty_id=?
            ORDER BY s.started_at DESC
        """, (faculty_id,)).fetchall()

    conn.close()
    return jsonify([dict(r) for r in rows])


@faculty_bp.route('/sessions/<int:sess_id>/end', methods=['PUT'])
def end_session(sess_id):
    err = require_faculty()
    if err: return err

    faculty_id = session.get('ref_id')
    conn = get_db()

    # Verify ownership (admin can end any)
    if session.get('role') != 'admin':
        sess = conn.execute(
            "SELECT faculty_id FROM sessions WHERE id=?", (sess_id,)
        ).fetchone()
        if not sess or sess['faculty_id'] != faculty_id:
            conn.close()
            return jsonify({"error": "Not your session"}), 403

    conn.execute("UPDATE sessions SET ended_at=datetime('now') WHERE id=?", (sess_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Session ended"})


@faculty_bp.route('/sessions/<int:sess_id>/attendance', methods=['GET'])
def session_attendance(sess_id):
    err = require_faculty()
    if err: return err

    conn = get_db()
    rows = conn.execute("""
        SELECT a.*, st.name AS student_name, st.roll_number
        FROM attendance a
        JOIN students st ON a.student_id=st.id
        WHERE a.session_id=?
        ORDER BY a.marked_at
    """, (sess_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ── QR Code ────────────────────────────────────────────────────────────────────

@faculty_bp.route('/qr/<int:sess_id>', methods=['POST'])
def generate_qr(sess_id):
    err = require_faculty()
    if err: return err

    faculty_id = session.get('ref_id')
    conn = get_db()

    sess = conn.execute(
        "SELECT * FROM sessions WHERE id=? AND ended_at IS NULL", (sess_id,)
    ).fetchone()
    if not sess:
        conn.close()
        return jsonify({"error": "Session not found or already ended"}), 404

    # Only session owner or admin can generate QR
    if session.get('role') != 'admin' and sess['faculty_id'] != faculty_id:
        conn.close()
        return jsonify({"error": "Not your session"}), 403

    qr_data = generate_qr_token(sess_id)
    conn.execute(
        "UPDATE sessions SET qr_token=?, qr_expires_at=? WHERE id=?",
        (qr_data['token'], qr_data['expires_at'], sess_id)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "qr_image":   qr_data['qr_image'],
        "expires_at": qr_data['expires_at']
    })


# ── Classrooms (read-only for faculty) ────────────────────────────────────────

@faculty_bp.route('/classrooms', methods=['GET'])
def list_classrooms():
    err = require_faculty()
    if err: return err

    conn = get_db()
    rows = conn.execute("SELECT * FROM classrooms ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
