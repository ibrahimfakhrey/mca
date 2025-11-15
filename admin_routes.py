from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from extensions import db
from models import Admin, Teacher, Student, Course, Enrollment, Session, Attendance
from auth import role_required


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/dashboard')
@role_required('admin')
def dashboard():
    stats = {
        'teachers': Teacher.query.count(),
        'students': Student.query.count(),
        'courses': Course.query.count(),
        'sessions': Session.query.count(),
    }
    return render_template('admin/dashboard.html', stats=stats)


# Manage Teachers
@admin_bp.route('/teachers', methods=['GET', 'POST'])
@role_required('admin')
def teachers():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        if Teacher.query.filter_by(email=email).first():
            flash('Teacher with this email already exists', 'warning')
        else:
            t = Teacher(name=name, email=email)
            t.set_password(password or 'teacher123')
            db.session.add(t)
            db.session.commit()
            flash('Teacher added', 'success')
        return redirect(url_for('admin.teachers'))
    teachers = Teacher.query.all()
    return render_template('admin/teachers.html', teachers=teachers)


@admin_bp.route('/teachers/<int:teacher_id>/delete')
@role_required('admin')
def delete_teacher(teacher_id):
    t = Teacher.query.get_or_404(teacher_id)
    db.session.delete(t)
    db.session.commit()
    flash('Teacher deleted', 'success')
    return redirect(url_for('admin.teachers'))


# Manage Students
@admin_bp.route('/students', methods=['GET', 'POST'])
@role_required('admin')
def students():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        s = Student(name=name, phone=phone, email=email)
        db.session.add(s)
        db.session.commit()
        flash('Student added', 'success')
        return redirect(url_for('admin.students'))
    students = Student.query.all()
    return render_template('admin/students.html', students=students)


@admin_bp.route('/students/<int:student_id>/delete')
@role_required('admin')
def delete_student(student_id):
    s = Student.query.get_or_404(student_id)
    db.session.delete(s)
    db.session.commit()
    flash('Student deleted', 'success')
    return redirect(url_for('admin.students'))


# Manage Courses
@admin_bp.route('/courses', methods=['GET', 'POST'])
@role_required('admin')
def courses():
    if request.method == 'POST':
        name = request.form.get('name')
        subject = request.form.get('subject')
        description = request.form.get('description')
        teacher_id = request.form.get('teacher_id') or None
        start_date = request.form.get('start_date') or None
        end_date = request.form.get('end_date') or None

        course = Course(
            name=name,
            subject=subject,
            description=description,
            teacher_id=int(teacher_id) if teacher_id else None,
            start_date=datetime.fromisoformat(start_date).date() if start_date else None,
            end_date=datetime.fromisoformat(end_date).date() if end_date else None,
        )
        db.session.add(course)
        db.session.commit()
        flash('Course added', 'success')
        return redirect(url_for('admin.courses'))

    courses = Course.query.all()
    teachers = Teacher.query.all()
    return render_template('admin/courses.html', courses=courses, teachers=teachers)


@admin_bp.route('/courses/<int:course_id>/delete')
@role_required('admin')
def delete_course(course_id):
    c = Course.query.get_or_404(course_id)
    db.session.delete(c)
    db.session.commit()
    flash('Course deleted', 'success')
    return redirect(url_for('admin.courses'))


@admin_bp.route('/courses/<int:course_id>/assign', methods=['GET', 'POST'])
@role_required('admin')
def assign_students(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == 'POST':
        student_id = int(request.form.get('student_id'))
        if not Enrollment.query.filter_by(student_id=student_id, course_id=course.id).first():
            db.session.add(Enrollment(student_id=student_id, course_id=course.id, payment_status='unpaid'))
            db.session.commit()
            flash('Student assigned', 'success')
        else:
            flash('Student already enrolled', 'warning')
        return redirect(url_for('admin.assign_students', course_id=course.id))
    students = Student.query.all()
    enrollments = Enrollment.query.filter_by(course_id=course.id).all()
    return render_template('admin/assign_students.html', course=course, students=students, enrollments=enrollments)


# Sessions management
@admin_bp.route('/courses/<int:course_id>/sessions', methods=['GET', 'POST'])
@role_required('admin')
def sessions(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == 'POST':
        dt = request.form.get('date')
        notes = request.form.get('notes')
        s = Session(course_id=course.id, date=datetime.fromisoformat(dt).date(), notes=notes)
        db.session.add(s)
        db.session.commit()
        flash('Session added', 'success')
        return redirect(url_for('admin.sessions', course_id=course.id))
    sessions = Session.query.filter_by(course_id=course.id).order_by(Session.date.asc()).all()
    return render_template('admin/sessions.html', course=course, sessions=sessions)


@admin_bp.route('/courses/<int:course_id>/sessions/<int:session_id>/delete')
@role_required('admin')
def delete_session(course_id, session_id):
    s = Session.query.get_or_404(session_id)
    db.session.delete(s)
    db.session.commit()
    flash('Session deleted', 'success')
    return redirect(url_for('admin.sessions', course_id=course_id))


# Attendance
@admin_bp.route('/courses/<int:course_id>/attendance', methods=['GET', 'POST'])
@role_required('admin')
def attendance(course_id):
    course = Course.query.get_or_404(course_id)
    sessions = Session.query.filter_by(course_id=course.id).order_by(Session.date.asc()).all()
    enrollments = Enrollment.query.filter_by(course_id=course.id).all()
    students = [e.student for e in enrollments]

    selected_session_id = request.args.get('session_id', type=int)
    if request.method == 'POST':
        selected_session_id = int(request.form.get('session_id'))
        for student in students:
            present_val = request.form.get(f'present_{student.id}')
            att = Attendance.query.filter_by(session_id=selected_session_id, student_id=student.id).first()
            if not att:
                att = Attendance(session_id=selected_session_id, student_id=student.id)
            att.present = bool(present_val)
            db.session.add(att)
        db.session.commit()
        flash('Attendance saved', 'success')
        return redirect(url_for('admin.attendance', course_id=course.id, session_id=selected_session_id))

    attendance_map = {}
    if selected_session_id:
        for student in students:
            att = Attendance.query.filter_by(session_id=selected_session_id, student_id=student.id).first()
            attendance_map[student.id] = att.present if att else False

    return render_template('admin/attendance.html', course=course, sessions=sessions, students=students, selected_session_id=selected_session_id, attendance_map=attendance_map)


# Payments
@admin_bp.route('/courses/<int:course_id>/payments', methods=['GET', 'POST'])
@role_required('admin')
def payments(course_id):
    course = Course.query.get_or_404(course_id)
    enrollments = Enrollment.query.filter_by(course_id=course.id).all()
    if request.method == 'POST':
        for e in enrollments:
            status = request.form.get(f'payment_{e.id}', 'unpaid')
            e.payment_status = status
            db.session.add(e)
        db.session.commit()
        flash('Payment statuses updated', 'success')
        return redirect(url_for('admin.payments', course_id=course.id))
    return render_template('admin/payments.html', course=course, enrollments=enrollments)


# Reports
@admin_bp.route('/reports')
@role_required('admin')
def reports():
    courses = Course.query.all()
    report_data = []
    for course in courses:
        sessions = Session.query.filter_by(course_id=course.id).count()
        enrollments = Enrollment.query.filter_by(course_id=course.id).all()
        paid = sum(1 for e in enrollments if e.payment_status == 'paid')
        report_data.append({
            'course': course,
            'sessions_count': sessions,
            'students_count': len(enrollments),
            'paid_count': paid,
        })
    return render_template('admin/reports.html', report_data=report_data)