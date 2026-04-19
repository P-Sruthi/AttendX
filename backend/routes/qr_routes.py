"""
routes/qr_routes.py - QR Code Generation & Session Lookup
==========================================================
POST /api/qr/generate/<session_id>  → generate QR for session
GET  /api/qr/session/<session_id>   → get active session info for student
"""

from flask import Blueprint, jsonify, session as flask_session
from database import get_db
from utils.qr_utils import generate_qr_token

qr_bp = Blueprint('qr', __name__)


@qr_bp.route('/generate/<int:session_id>', methods=['POST'])
def generate_qr(session_id):
    """Generate a fresh QR code for a session (admin only)."""
    if flask_session.get('role') != 'admin':
        return jsonify({"error": "Admin access required"}), 403

    conn = get_db()
    sess = conn.execute(
        "SELECT * FROM sessions WHERE id = ? AND ended_at IS NULL", (session_id,)
    ).fetchone()

    if not sess:
        conn.close()
        return jsonify({"error": "Session not found or already ended"}), 404

    qr_data = generate_qr_token(session_id)

    conn.execute(
        "UPDATE sessions SET qr_token = ?, qr_expires_at = ? WHERE id = ?",
        (qr_data['token'], qr_data['expires_at'], session_id)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "message":    "QR generated",
        "qr_image":   qr_data['qr_image'],
        "expires_at": qr_data['expires_at']
    })


@qr_bp.route('/session/<int:session_id>', methods=['GET'])
def get_session_info(session_id):
    """Return basic session info for the student attendance form."""
    conn = get_db()
    sess = conn.execute(
        """SELECT s.id, s.subject, s.started_at,
                  c.name AS classroom_name, c.latitude, c.longitude, c.radius_m,
                  CASE WHEN s.qr_token IS NOT NULL THEN 1 ELSE 0 END AS has_qr
           FROM sessions s JOIN classrooms c ON s.classroom_id = c.id
           WHERE s.id = ? AND s.ended_at IS NULL""",
        (session_id,)
    ).fetchone()
    conn.close()

    if not sess:
        return jsonify({"error": "Session not found or ended"}), 404

    return jsonify(dict(sess))
