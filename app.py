from datetime import date
from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from werkzeug.security import generate_password_hash

from extensions import db, login_manager


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mca.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    login_manager.init_app(app)

    # Import models and blueprints after extensions are ready
    from models import Admin, Teacher
    from auth import auth_bp, user_loader_init
    from admin_routes import admin_bp
    from teacher_routes import teacher_bp

    user_loader_init(login_manager)

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(teacher_bp)

    @app.route('/')
    def index():
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif role == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        return render_template('index.html')

    # Create tables and default admin user on first run
    with app.app_context():
        db.create_all()
        if not Admin.query.first():
            # Create a default admin for convenience
            admin = Admin(username='admin', email='admin@mca.local', password_hash=generate_password_hash('admin123'))
            db.session.add(admin)
            db.session.commit()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5050, debug=True)