"""
Upload Route — handles PDF upload, validation, and parsing.
"""
import os
import uuid
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from backend.database.db import db
from backend.models.exam import Exam
from backend.models.question import Question
from backend.services.pdf_processor.validator import validate_pdf, PDFValidationError
from backend.services.pdf_processor.extractor import extract_text_from_pdf
from backend.services.pdf_processor.parser import parse_questions

upload_bp = Blueprint('upload', __name__)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in current_app.config.get('ALLOWED_EXTENSIONS', {'pdf'})


@upload_bp.route('/upload', methods=['POST'])
def upload_pdf():
    """Upload and parse a PDF question paper."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided. Please select a PDF file.'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected.'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only PDF files are accepted.'}), 400

    # Save uploaded file
    filename = secure_filename(file.filename)
    unique_filename = f'{uuid.uuid4().hex}_{filename}'
    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, unique_filename)
    file.save(file_path)

    try:
        # Validate PDF
        validation = validate_pdf(file_path)

        # Extract text
        pages_data = extract_text_from_pdf(file_path)

        # Parse questions
        parsed_questions = parse_questions(pages_data)

        if not parsed_questions:
            return jsonify({
                'error': 'No questions could be detected in this PDF. Please check the document format.',
                'pages': validation.get('page_count', 0),
            }), 422

        # Get optional exam settings from form
        exam_title = request.form.get('title', filename.replace('.pdf', '').replace('_', ' '))
        duration = int(request.form.get('duration', 60))
        subject_code = request.form.get('subject_code') or None
        description = request.form.get('description') or None

        # Calculate total_marks from parsed questions
        total_marks = sum(q.get('marks') or 0 for q in parsed_questions) or None

        # Create exam record
        exam = Exam(
            title=exam_title,
            description=description,
            subject_code=subject_code,
            original_filename=filename,
            file_path=file_path,
            total_questions=len(parsed_questions),
            total_marks=total_marks,
            duration_minutes=duration,
            status='parsed',
            parsed_at=datetime.now(timezone.utc),
        )
        db.session.add(exam)
        db.session.flush()  # Get exam.id before inserting questions

        # Insert question records with deterministic order index
        order_counter = 0
        for pq in parsed_questions:
            question = Question(
                exam_id=exam.id,
                question_number=pq['number'],
                question_order_index=order_counter,
                question_text=pq['text'],
                question_type=pq['type'],
                marks=pq.get('marks'),
                page_number=pq.get('page'),
            )
            if pq.get('options'):
                question.options = pq['options']
            # Correct answer provided in PDF (e.g. answer key exams) — stored but never sent to students
            if pq.get('correct_answer'):
                question.correct_answer = pq['correct_answer']

            db.session.add(question)
            db.session.flush()  # Get question.id for sub-questions
            order_counter += 1

            # Add sub-questions
            sub_order = 0
            for sq in pq.get('sub_questions', []):
                sub_q = Question(
                    exam_id=exam.id,
                    question_number=pq['number'],
                    question_order_index=sub_order,
                    question_text=sq['text'],
                    question_type=sq.get('type', 'short_answer'),
                    parent_question_id=question.id,
                    sub_label=sq.get('label'),
                )
                db.session.add(sub_q)
                sub_order += 1

        db.session.commit()

        # ── Upload original PDF to S3 (if AWS_DEPLOYMENT=true) ──────────────
        s3_file_path = None
        try:
            from backend.config.aws_config import upload_exam_pdf_to_s3, AWS_DEPLOYMENT
            if AWS_DEPLOYMENT:
                s3_file_path = upload_exam_pdf_to_s3(file_path, unique_filename)
                if s3_file_path and s3_file_path != file_path:
                    exam.file_path = s3_file_path  # store S3 key in DB
                    db.session.commit()
        except Exception as s3_err:
            current_app.logger.warning(f'S3 upload of source PDF skipped: {s3_err}')

        return jsonify({
            'success': True,
            'exam': exam.to_dict(),
            'questions_parsed': len(parsed_questions),
            'question_types': _get_type_summary(parsed_questions),
        }), 201

    except PDFValidationError as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({'error': f'Failed to process PDF: {str(e)}'}), 500


def _get_type_summary(questions):
    """Get a count of each question type."""
    types = {}
    for q in questions:
        t = q['type']
        types[t] = types.get(t, 0) + 1
    return types
