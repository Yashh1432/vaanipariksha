"""
Admin Routes — dashboard data endpoints for the examiner.
"""
from flask import Blueprint, jsonify
from backend.models.exam import Exam
from backend.models.session import ExamSession
from backend.models.response import Response

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/admin/sessions', methods=['GET'])
def get_all_sessions():
    """Get all exam sessions for the examiner dashboard."""
    sessions = ExamSession.query.order_by(ExamSession.created_at.desc()).all()
    result = []
    for s in sessions:
        exam = Exam.query.get(s.exam_id)
        result.append({
            **s.to_dict(),
            'exam_title': exam.title if exam else 'Unknown',
            'total_questions': exam.total_questions if exam else 0,
        })
    return jsonify({'sessions': result})


@admin_bp.route('/admin/sessions/completed', methods=['GET'])
def get_completed_sessions():
    """
    Get all completed sessions with answer PDF download URLs.
    Used by the examiner to review submitted answers.
    """
    sessions = ExamSession.query.filter_by(status='completed')\
        .order_by(ExamSession.end_time.desc()).all()

    result = []
    for s in sessions:
        exam = Exam.query.get(s.exam_id)
        row = s.to_dict()
        row['exam_title'] = exam.title if exam else 'Unknown'
        row['subject_code'] = exam.subject_code if exam else None
        row['total_questions'] = exam.total_questions if exam else 0
        # Build the download URL only if a PDF was generated
        if s.generated_pdf_path:
            row['download_url'] = f'/api/exam/{s.id}/download'
        else:
            row['download_url'] = None
        # Response summary
        responses = Response.query.filter_by(session_id=s.id).all()
        row['answered'] = sum(1 for r in responses if r.status == 'answered')
        row['skipped'] = sum(1 for r in responses if r.status == 'skipped')
        result.append(row)

    return jsonify({'sessions': result})


@admin_bp.route('/admin/sessions/<exam_id>', methods=['GET'])
def get_sessions_for_exam(exam_id):
    """Get all sessions for a specific exam (for examiner drill-down)."""
    sessions = ExamSession.query.filter_by(exam_id=exam_id)\
        .order_by(ExamSession.created_at.desc()).all()

    exam = Exam.query.get(exam_id)
    result = []
    for s in sessions:
        row = s.to_dict()
        row['exam_title'] = exam.title if exam else 'Unknown'
        if s.generated_pdf_path:
            row['download_url'] = f'/api/exam/{s.id}/download'
        else:
            row['download_url'] = None
        result.append(row)

    return jsonify({'sessions': result, 'exam': exam.to_dict() if exam else None})


@admin_bp.route('/admin/exams', methods=['GET'])
def get_all_exams():
    """Get all uploaded exams for the examiner dashboard."""
    exams = Exam.query.order_by(Exam.created_at.desc()).all()
    return jsonify({'exams': [e.to_dict() for e in exams]})


@admin_bp.route('/admin/stats', methods=['GET'])
def get_stats():
    """Get overall platform statistics."""
    return jsonify({
        'total_exams': Exam.query.count(),
        'total_sessions': ExamSession.query.count(),
        'active_sessions': ExamSession.query.filter_by(status='active').count(),
        'completed_sessions': ExamSession.query.filter_by(status='completed').count(),
    })
