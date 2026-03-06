"""
Admin Routes — dashboard data endpoints for the examiner.
"""
from flask import Blueprint, jsonify
from backend.database.db import get_db

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin/sessions', methods=['GET'])
def get_all_sessions():
    """Get all exam sessions for the examiner dashboard."""
    db = get_db()
    sessions = list(db.sessions.find().sort("created_at", -1))
    
    result = []
    for s in sessions:
        exam = db.exams.find_one({"id": s.get("exam_id")})
        s.pop('_id', None)  # remove mongo internal id
        result.append({
            **s,
            'exam_title': exam.get("title") if exam else 'Unknown',
            'total_questions': exam.get("total_questions") if exam else 0,
        })
    return jsonify({'sessions': result})

@admin_bp.route('/admin/sessions/completed', methods=['GET'])
def get_completed_sessions():
    """
    Get all completed sessions with answer PDF download URLs.
    Used by the examiner to review submitted answers.
    """
    db = get_db()
    sessions = list(db.sessions.find({"status": "completed"}).sort("end_time", -1))

    result = []
    for s in sessions:
        exam = db.exams.find_one({"id": s.get("exam_id")})
        s.pop('_id', None)
        
        row = s
        row['exam_title'] = exam.get("title") if exam else 'Unknown'
        row['subject_code'] = exam.get("subject_code") if exam else None
        row['total_questions'] = exam.get("total_questions") if exam else 0
        
        # Build the download URL only if a PDF was generated
        if s.get("generated_pdf_path"):
            row['download_url'] = f'/api/exam/{s["id"]}/download'
        else:
            row['download_url'] = None
            
        # Response summary
        responses = list(db.responses.find({"session_id": s["id"]}))
        row['answered'] = sum(1 for r in responses if r.get('status') == 'answered')
        row['skipped'] = sum(1 for r in responses if r.get('status') == 'skipped')
        result.append(row)

    return jsonify({'sessions': result})

@admin_bp.route('/admin/sessions/<exam_id>', methods=['GET'])
def get_sessions_for_exam(exam_id):
    """Get all sessions for a specific exam (for examiner drill-down)."""
    db = get_db()
    sessions = list(db.sessions.find({"exam_id": exam_id}).sort("created_at", -1))
    exam = db.exams.find_one({"id": exam_id})
    if exam:
        exam.pop('_id', None)

    result = []
    for s in sessions:
        s.pop('_id', None)
        row = s
        row['exam_title'] = exam.get("title") if exam else 'Unknown'
        if s.get("generated_pdf_path"):
            row['download_url'] = f'/api/exam/{s["id"]}/download'
        else:
            row['download_url'] = None
        result.append(row)

    return jsonify({'sessions': result, 'exam': exam})

@admin_bp.route('/admin/exams', methods=['GET'])
def get_all_exams():
    """Get all uploaded exams for the examiner dashboard."""
    db = get_db()
    exams = list(db.exams.find().sort("created_at", -1))
    for e in exams:
        e.pop('_id', None)
    return jsonify({'exams': exams})

@admin_bp.route('/admin/stats', methods=['GET'])
def get_stats():
    """Get overall platform statistics."""
    db = get_db()
    return jsonify({
        'total_exams': db.exams.count_documents({}),
        'total_sessions': db.sessions.count_documents({}),
        'active_sessions': db.sessions.count_documents({"status": "active"}),
        'completed_sessions': db.sessions.count_documents({"status": "completed"}),
    })

