"""
Voice Routes — processes voice command text and returns actions.
"""
from flask import Blueprint, request, jsonify, current_app
import os
import uuid
from backend.services.voice_engine.commands import CommandProcessor
from backend.services.session_manager.state import SessionManager
from backend.models.session import ExamSession
from backend.models.question import Question
from backend.database.db import get_db

voice_bp = Blueprint('voice', __name__)

# Per-session command processors
_processors = {}


def _get_processor(session_id):
    if session_id not in _processors:
        _processors[session_id] = CommandProcessor()
    return _processors[session_id]


@voice_bp.route('/voice/process_audio', methods=['POST'])
def process_audio_command():
    """
    Process an uploaded audio blob, extract text via Vosk STT,
    and return the computed action.
    """
    if 'audio' not in request.files:
        return jsonify({'error': 'No audio file provided.'}), 400

    session_id = request.form.get('session_id')
    if not session_id:
        return jsonify({'error': 'session_id is required.'}), 400

    db = get_db()
    session_doc = db.sessions.find_one({'id': session_id})
    if not session_doc:
        return jsonify({'error': 'Session not found.'}), 404
    session = ExamSession.from_dict(session_doc)

    audio_file = request.files['audio']
    
    # Save audio temporarily
    temp_dir = current_app.config['TEMP_AUDIO_FOLDER']
    os.makedirs(temp_dir, exist_ok=True)
    temp_path = os.path.join(temp_dir, f"{session_id}_{uuid.uuid4().hex[:8]}.wav")
    audio_file.save(temp_path)

    try:
        # 1. Process with Vosk STT
        from backend.services.voice_engine.stt import STTEngine
        model_path = current_app.config.get('VOSK_MODEL_PATH')
        stt = STTEngine(model_path=model_path)
        
        stt_result = stt.recognize_from_file(temp_path, sample_rate=16000)
        text = stt_result.get('text', '')
        confidence = stt_result.get('confidence', 1.0)
        stt_error = stt_result.get('error')
        
        print(f"[STT] Extracted text: '{text}' with confidence: {confidence} (error={stt_error})")

        if stt_error:
            # STT engine not available or failed — surface a clear message
            return jsonify({
                'action': 'error',
                'message': 'Speech engine is not available. Please ensure the offline Vosk model is installed and VOSK_MODEL_PATH is correct.',
                'data': {'stt_error': stt_error}
            })

        if not text:
            # If nothing was heard, return early so frontend re-listens
            return jsonify({
                'action': 'error',
                'message': 'I didn\'t catch that. Could you please repeat?',
                'data': {}
            })

        # 2. Build session state
        total_questions = db.questions.count_documents({
            'exam_id': session.exam_id,
            'parent_question_id': None
        })

        session_state = {
            'total_questions': total_questions,
            'current_index': session.current_question_index,
            'answered_count': session.answered_count or 0,
            'skipped_count': session.skipped_count or 0,
            'time_remaining_seconds': session.time_remaining_seconds or 0,
        }

        # 3. Process the Command using existing intelligence
        processor = _get_processor(session_id)
        result = processor.process(
            text=text,
            session_state=session_state,
            confidence=confidence,
            confidence_threshold=current_app.config.get('CONFIDENCE_THRESHOLD', 0.7)
        )

        return jsonify(result)
        
    finally:
        # Clean up temporary audio file
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


@voice_bp.route('/voice/command', methods=['POST'])
def process_voice_command():
    """
    Process a voice command text and return the appropriate action.

    Expects JSON: {
        "session_id": str,
        "text": str,
        "confidence": float (optional)
    }
    """
    data = request.get_json() or {}
    session_id = data.get('session_id')
    text = data.get('text', '')
    confidence = data.get('confidence', 1.0)

    if not session_id:
        return jsonify({'error': 'session_id is required.'}), 400

    db = get_db()
    session_doc = db.sessions.find_one({'id': session_id})
    if not session_doc:
        return jsonify({'error': 'Session not found.'}), 404
    session = ExamSession.from_dict(session_doc)

    # Get total questions
    total_questions = db.questions.count_documents({
        'exam_id': session.exam_id,
        'parent_question_id': None
    })

    # Build session state for command processor
    session_state = {
        'total_questions': total_questions,
        'current_index': session.current_question_index,
        'answered_count': session.answered_count or 0,
        'skipped_count': session.skipped_count or 0,
        'time_remaining_seconds': session.time_remaining_seconds or 0,
    }

    # Process command
    processor = _get_processor(session_id)
    result = processor.process(
        text=text,
        session_state=session_state,
        confidence=confidence,
        confidence_threshold=0.7
    )

    return jsonify(result)


@voice_bp.route('/voice/format', methods=['POST'])
def format_question_for_speech():
    """
    Format a question for TTS output (returns text to be spoken by browser TTS).

    Expects JSON: { "question_id": str }
    """
    data = request.get_json() or {}
    question_id = data.get('question_id')

    if not question_id:
        return jsonify({'error': 'question_id is required.'}), 400

    from backend.services.voice_engine.tts import TTSEngine
    tts = TTSEngine()

    db = get_db()
    question_doc = db.questions.find_one({'id': question_id})
    if not question_doc:
        return jsonify({'error': 'Question not found.'}), 404
    question = Question.from_dict(question_doc)

    # Format for speech
    q_dict = question.to_dict()
    speech_text = tts.format_question_for_speech(q_dict)

    return jsonify({
        'speech_text': speech_text,
        'question': q_dict,
    })

