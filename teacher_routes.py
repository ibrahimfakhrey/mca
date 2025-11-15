from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from extensions import db
from models import Teacher, Course, Enrollment, Session, Attendance
from auth import role_required


teacher_bp = Blueprint('teacher', __name__, url_prefix='/teacher')


@teacher_bp.route('/dashboard')
@role_required('teacher')
def dashboard():
    courses = Course.query.filter_by(teacher_id=current_user.id).all()
    return render_template('teacher/dashboard.html', courses=courses)


@teacher_bp.route('/courses')
@role_required('teacher')
def courses():
    courses = Course.query.filter_by(teacher_id=current_user.id).all()
    return render_template('teacher/courses.html', courses=courses)


@teacher_bp.route('/courses/<int:course_id>/sessions', methods=['GET', 'POST'])
@role_required('teacher')
def course_sessions(course_id):
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id:
        flash('You are not assigned to this course.', 'danger')
        return redirect(url_for('teacher.courses'))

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
        return redirect(url_for('teacher.course_sessions', course_id=course.id, session_id=selected_session_id))

    attendance_map = {}
    if selected_session_id:
        for student in students:
            att = Attendance.query.filter_by(session_id=selected_session_id, student_id=student.id).first()
            attendance_map[student.id] = att.present if att else False

    return render_template('teacher/sessions.html', course=course, sessions=sessions, students=students, selected_session_id=selected_session_id, attendance_map=attendance_map)


@teacher_bp.route('/courses/<int:course_id>/students')
@role_required('teacher')
def course_students(course_id):
    course = Course.query.get_or_404(course_id)
    if course.teacher_id != current_user.id:
        flash('You are not assigned to this course.', 'danger')
        return redirect(url_for('teacher.courses'))
    enrollments = Enrollment.query.filter_by(course_id=course.id).all()
    students = [e.student for e in enrollments]
    sessions = Session.query.filter_by(course_id=course.id).order_by(Session.date.asc()).all()

    attendance_summary = {}
    for student in students:
        total = len(sessions)
        present = 0
        for s in sessions:
            att = Attendance.query.filter_by(session_id=s.id, student_id=student.id).first()
            if att and att.present:
                present += 1
        attendance_summary[student.id] = {'student': student, 'present': present, 'total': total}

    return render_template('teacher/students.html', course=course, students=students, sessions=sessions, attendance_summary=attendance_summary)