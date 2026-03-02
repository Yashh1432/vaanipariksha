"""
Page Routes — serves HTML pages (role-split: student vs examiner).
"""
from flask import Blueprint, render_template, redirect, url_for, request
from backend.extensions import cache

pages_bp = Blueprint('pages', __name__)


@pages_bp.route('/')
def student_home():
    """
    Student landing page.
    Examiner shares a URL like /?exam=<exam_id> so the student lands
    directly on the voice-enrollment flow for that specific exam.
    If no exam_id is given, all available exams are listed by voice.
    """
    exam_id = request.args.get('exam')
    return render_template('student_home.html', exam_id=exam_id or '')


@pages_bp.route('/exam/<session_id>')
def exam_page(session_id):
    """Render the voice exam interface (student-facing, no examiner nav)."""
    return render_template('exam.html', session_id=session_id)


@pages_bp.route('/examiner')
def examiner_page():
    """
    Examiner dashboard — upload PDFs, view sessions, download submitted answer PDFs.
    Accessible to anyone with the URL (no password for hackathon demo).
    """
    return render_template('examiner.html')


# Legacy redirect so any bookmarks to /dashboard still work
@pages_bp.route('/dashboard')
def dashboard_redirect():
    return redirect(url_for('pages.examiner_page'))
