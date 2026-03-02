"""
Exam Routes — session management, answer saving, progress, and PDF generation.
"""
import os
from flask import Blueprint, request, jsonify, current_app, send_file
from backend.database.db import db
from backend.models.exam import Exam
from backend.models.question import Question
from backend.models.session import ExamSession
from backend.models.response import Response
from backend.services.session_manager.state import SessionManager
from backend.services.session_manager.progress import ProgressTracker
from backend.services.answer_generator.generator import generate_answer_pdf
from backend.services.answer_generator.mapper import map_answers_to_questions, prepare_exam_data
from backend.services.security.cleanup import delete_temp_audio
from backend.extensions import cache

exam_bp = Blueprint('exam', __name__)


@exam_bp.route('/exam/start', methods=['POST'])
def start_exam():
    """Start a new exam session."""
    data = request.get_json() or {}
    exam_id = data.get('exam_id')
    student_name = data.get('student_name', 'Student')
    student_id = data.get('student_id') or None

    if not exam_id:
        return jsonify({'error': 'exam_id is required.'}), 400

    exam = Exam.query.get(exam_id)
    if not exam:
        return jsonify({'error': 'Exam not found.'}), 404

    # Check for existing active session (crash recovery)
    existing = ExamSession.query.filter_by(
        exam_id=exam_id, student_name=student_name
    ).filter(ExamSession.status.in_(['active', 'crashed'])).first()

    if existing:
        # Recover session
        SessionManager.recover_session(existing.id)
        return jsonify({
            'success': True,
            'session': existing.to_dict(),
            'recovered': True,
            'message': 'Previous session recovered.',
        }), 200

    # Create new session
    session = SessionManager.create_session(
        exam_id=exam_id,
        student_name=student_name,
        student_id=student_id,
        duration_minutes=exam.duration_minutes
    )

    return jsonify({
        'success': True,
        'session': session.to_dict(),
        'recovered': False,
    }), 201


@exam_bp.route('/exam/<session_id>/questions', methods=['GET'])
@cache.cached(timeout=60, query_string=True)
def get_questions(session_id):
    """Get all questions for an exam session."""
    session = ExamSession.query.get(session_id)
    if not session:
        return jsonify({'error': 'Session not found.'}), 404

    questions = Question.query.filter_by(
        exam_id=session.exam_id,
        parent_question_id=None
    ).order_by(Question.question_number).all()

    # Get response statuses
    statuses = ProgressTracker.get_question_statuses(session_id)

    question_list = []
    for q in questions:
        q_dict = q.to_dict()
        q_status = statuses.get(q.id, {})
        q_dict['answer_status'] = q_status.get('status', 'unanswered')
        question_list.append(q_dict)

    return jsonify({
        'questions': question_list,
        'total': len(question_list),
        'current_index': session.current_question_index,
    })


@exam_bp.route('/exam/<session_id>/answer', methods=['POST'])
def save_answer(session_id):
    """Save an answer for a question."""
    session = ExamSession.query.get(session_id)
    if not session:
        return jsonify({'error': 'Session not found.'}), 404
    if session.status != 'active':
        return jsonify({'error': 'Session is not active.'}), 400

    data = request.get_json() or {}
    question_id = data.get('question_id')
    answer_text = data.get('answer_text', '')
    confidence = data.get('confidence', 1.0)

    if not question_id:
        return jsonify({'error': 'question_id is required.'}), 400

    response = SessionManager.save_answer(
        session_id=session_id,
        question_id=question_id,
        answer_text=answer_text,
        confidence=confidence,
    )

    return jsonify({
        'success': True,
        'response': response.to_dict(),
    })


@exam_bp.route('/exam/<session_id>/skip', methods=['POST'])
def skip_question(session_id):
    """Skip a question."""
    data = request.get_json() or {}
    question_id = data.get('question_id')

    if not question_id:
        return jsonify({'error': 'question_id is required.'}), 400

    SessionManager.skip_question(session_id, question_id)
    return jsonify({'success': True})


@exam_bp.route('/exam/<session_id>/progress', methods=['GET'])
def get_progress(session_id):
    """Get progress for an exam session."""
    progress = SessionManager.get_progress(session_id)
    if not progress:
        return jsonify({'error': 'Session not found.'}), 404
    return jsonify(progress)


@exam_bp.route('/exam/<session_id>/navigate', methods=['POST'])
def navigate(session_id):
    """Update current question index."""
    data = request.get_json() or {}
    index = data.get('index', 0)
    time_remaining = data.get('time_remaining')

    SessionManager.update_progress(session_id, current_index=index, time_remaining=time_remaining)
    return jsonify({'success': True, 'current_index': index})


@exam_bp.route('/exam/<session_id>/autosave', methods=['POST'])
def autosave(session_id):
    """Auto-save session state for crash recovery."""
    data = request.get_json() or {}
    time_remaining = data.get('time_remaining')

    if time_remaining is not None:
        SessionManager.update_progress(session_id, time_remaining=time_remaining)

    snapshot = SessionManager.auto_save(session_id)
    if snapshot:
        return jsonify({'success': True, 'auto_saved': True})
    return jsonify({'error': 'Session not found.'}), 404


@exam_bp.route('/exam/<session_id>/submit', methods=['POST'])
def submit_exam(session_id):
    """Submit exam and generate answer PDF, then upload to S3."""
    session = ExamSession.query.get(session_id)
    if not session:
        return jsonify({'error': 'Session not found.'}), 404

    # Get exam and questions
    exam = Exam.query.get(session.exam_id)
    questions = Question.query.filter_by(
        exam_id=exam.id, parent_question_id=None
    ).order_by(Question.question_order_index).all()

    # Get responses
    responses = Response.query.filter_by(session_id=session_id).all()

    # Prepare data
    exam_data = prepare_exam_data(exam, questions)
    response_map = map_answers_to_questions(questions, responses)

    # Generate PDF locally
    output_dir = current_app.config['GENERATED_PDFS_FOLDER']
    os.makedirs(output_dir, exist_ok=True)
    pdf_filename = f'{session_id}_answers.pdf'
    output_path = os.path.join(output_dir, pdf_filename)

    generate_answer_pdf(exam_data, response_map, output_path)

    # Upload to S3 if AWS is enabled
    s3_url = None
    try:
        from backend.config.aws_config import upload_pdf_to_s3, AWS_DEPLOYMENT
        if AWS_DEPLOYMENT:
            s3_url = upload_pdf_to_s3(output_path, pdf_filename)
    except ImportError:
        pass

    # Update session
    session.generated_pdf_path = s3_url or output_path
    SessionManager.complete_session(session_id)

    # Cleanup temp audio
    delete_temp_audio(current_app.config['TEMP_AUDIO_FOLDER'])

    return jsonify({
        'success': True,
        'message': 'Exam submitted successfully. Answer PDF generated.',
        'pdf_url': f'/api/exam/{session_id}/download',
        's3_url': s3_url,
    })


@exam_bp.route('/exam/<session_id>/download', methods=['GET'])
def download_pdf(session_id):
    """Download the generated answer PDF (local or via S3 presigned URL)."""
    from flask import redirect as flask_redirect
    session = ExamSession.query.get(session_id)
    if not session or not session.generated_pdf_path:
        return jsonify({'error': 'No PDF available for download.'}), 404

    pdf_path = session.generated_pdf_path

    # ── S3 path → generate presigned URL and redirect ────────────────────
    if pdf_path.startswith('s3://'):
        try:
            from backend.config.aws_config import get_s3_download_url, AWS_S3_BUCKET
            # strip s3://bucket/ prefix to get the key
            s3_key = pdf_path.replace(f's3://{AWS_S3_BUCKET}/', '')
            presigned = get_s3_download_url(s3_key, expiration=900)  # 15 min
            if presigned:
                return flask_redirect(presigned)
        except Exception as e:
            current_app.logger.error(f'S3 presigned URL error: {e}')
        return jsonify({'error': 'Could not generate S3 download link.'}), 500

    # ── Local file ────────────────────────────────────────────────────────
    if not os.path.exists(pdf_path):
        return jsonify({'error': 'PDF file not found on disk.'}), 404

    return send_file(
        pdf_path,
        as_attachment=True,
        download_name=f'VaaniPariksha_Answers_{session_id[:8]}.pdf',
        mimetype='application/pdf'
    )


@exam_bp.route('/exams', methods=['GET'])
@cache.cached(timeout=60, query_string=True)
def list_exams():
    """List all exams."""
    exams = Exam.query.order_by(Exam.created_at.desc()).all()
    return jsonify({'exams': [e.to_dict() for e in exams]})
