"""
routes/auth_routes.py  –  Authentication
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
"""

from flask import Blueprint, request, jsonify, session
import bcrypt
from database import get_db

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['POST'])
def login():
    data     = request.get_json()
    username = data.get('username','').strip()
    password = data.get('password','').strip()

    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    if not bcrypt.checkpw(password.encode(), user['password'].encode()):
        return jsonify({"error": "Invalid credentials"}), 401

    session['user_id']  = user['id']
    session['username'] = user['username']
    session['role']     = user['role']
    session['ref_id']   = user['ref_id']   # student_id or faculty_id
    session['branch']   = user['branch']   # branch for branch_admin

    return jsonify({
        "message":  "Login successful",
        "role":     user['role'],
        "username": user['username'],
        "ref_id":   user['ref_id'],
        "branch":   user['branch']
    })


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@auth_bp.route('/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    return jsonify({
        "user_id":  session['user_id'],
        "username": session['username'],
        "role":     session['role'],
        "ref_id":   session.get('ref_id'),
        "branch":   session.get('branch')
    })
