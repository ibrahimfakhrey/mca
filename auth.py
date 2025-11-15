from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, current_user
from werkzeug.security import check_password_hash
from extensions import db
from models import Admin, Teacher


auth_bp = Blueprint('auth', __name__)


def user_loader_init(login_manager):
    @login_manager.user_loader
    def load_user(user_id):
        role = session.get('role')
        if role == 'admin':
            return Admin.query.get(int(user_id))
        elif role == 'teacher':
            return Teacher.query.get(int(user_id))
        return None


def role_required(role):
    def decorator(fn):
        from functools import wraps

        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or session.get('role') != role:
                flash('Unauthorized. Please login with appropriate role.', 'danger')
                if role == 'admin':
                    return redirect(url_for('auth.admin_login'))
                else:
                    return redirect(url_for('auth.teacher_login'))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


@auth_bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username_or_email = request.form.get('username')
        password = request.form.get('password')
        user = Admin.query.filter((Admin.username == username_or_email) | (Admin.email == username_or_email)).first()
        if user and user.check_password(password):
            session['role'] = 'admin'
            login_user(user)
            return redirect(url_for('admin.dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('admin/login.html')


@auth_bp.route('/teacher/login', methods=['GET', 'POST'])
def teacher_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = Teacher.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session['role'] = 'teacher'
            login_user(user)
            return redirect(url_for('teacher.dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('teacher/login.html')


@auth_bp.route('/logout')
def logout():
    logout_user()
    session.pop('role', None)
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))