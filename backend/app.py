"""
Smart Attendance System  –  Flask App Factory
Roles: admin | faculty | student
"""

import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, render_template, send_from_directory
from flask_cors import CORS
from database import init_db

def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__),'..','frontend','templates'),
        static_folder=os.path.join(os.path.dirname(__file__),'..','frontend','static')
    )
    app.config['SECRET_KEY']         = os.environ.get('SECRET_KEY','smart-attend-dev-2024')
    app.config['UPLOAD_FOLDER']      = os.path.join(os.path.dirname(__file__),'static','uploads','faces')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
    CORS(app, supports_credentials=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    init_db()

    from routes.auth_routes       import auth_bp
    from routes.admin_routes      import admin_bp
    from routes.student_routes    import student_bp
    from routes.attendance_routes import attendance_bp
    from routes.qr_routes         import qr_bp
    from routes.faculty_routes    import faculty_bp
    from routes.timetable_routes  import timetable_bp

    app.register_blueprint(auth_bp,       url_prefix='/api/auth')
    app.register_blueprint(admin_bp,      url_prefix='/api/admin')
    app.register_blueprint(student_bp,    url_prefix='/api/students')
    app.register_blueprint(attendance_bp, url_prefix='/api/attendance')
    app.register_blueprint(qr_bp,         url_prefix='/api/qr')
    app.register_blueprint(faculty_bp,    url_prefix='/api/faculty')
    app.register_blueprint(timetable_bp,  url_prefix='/api/timetable')

    @app.route('/uploads/faces/<filename>')
    def serve_face(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    @app.route('/')
    def login_page():    return render_template('index.html')

    @app.route('/admin')
    @app.route('/admin/<path:p>')
    def admin_page(p=''):  return render_template('admin.html')

    @app.route('/faculty')
    @app.route('/faculty/<path:p>')
    def faculty_page(p=''): return render_template('faculty.html')

    @app.route('/student')
    @app.route('/student/<path:p>')
    def student_page(p=''): return render_template('student.html')

    return app

if __name__ == '__main__':
    app = create_app()
    print("="*55)
    print("  AttendAI  →  http://localhost:5000")
    print("  admin/admin123  |  faculty/faculty123  |  roll/pass1234")
    print("="*55)
    app.run(debug=True, host='0.0.0.0', port=5000)
