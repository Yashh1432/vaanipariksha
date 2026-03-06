"""
Session State Manager — handles session lifecycle, auto-save, and crash recovery.
"""
from datetime import datetime, timezone
from backend.database.db import get_db
from backend.models.session import ExamSession
from backend.models.response import Response
from backend.models.question import Question
from backend.services.security.encryption import get_encryption_handler


class SessionManager:
    """Manages exam session state, auto-save, and crash recovery."""

    @staticmethod
    def create_session(exam_id, student_name='Student', student_id=None, duration_minutes=60):
        db = get_db()
        """Create a new exam session."""
        exam_questions = db.questions.count_documents({
            'exam_id': exam_id, 
            'parent_question_id': None
        })

        session = ExamSession(
            exam_id=exam_id,
            student_name=student_name,
            student_id=student_id,
            current_question_index=0,
            status='active',
            time_remaining_seconds=duration_minutes * 60,
            unanswered_count=exam_questions,
        )
        db.sessions.insert_one(session.to_dict())

        # Pre-create one Response row per top-level question for deterministic querying
        questions = list(db.questions.find({
            'exam_id': exam_id, 
            'parent_question_id': None
        }).sort('question_order_index', 1))

        responses_to_insert = []
        for q in questions:
            resp = Response(
                session_id=session.id,
                question_id=q['id'],
                status='unanswered',
            )
            responses_to_insert.append(resp.to_dict())

        if responses_to_insert:
            db.responses.insert_many(responses_to_insert)

        return session

    @staticmethod
    def save_answer(session_id, question_id, answer_text, confidence=1.0, confirmed=True):
        """Save or update an answer for a question."""
        db = get_db()
        resp_data = db.responses.find_one({
            'session_id': session_id,
            'question_id': question_id
        })

        if not resp_data:
            response = Response(session_id=session_id, question_id=question_id)
            resp_data = response.to_dict()
        else:
            response = Response.from_dict(resp_data)

        old_status = response.status
        is_revision = old_status == 'answered'

        response.answer_text = answer_text
        response.confidence_score = confidence
        response.is_confirmed = confirmed
        response.status = 'answered'
        response.attempt_count = (response.attempt_count or 0) + 1
        if is_revision:
            response.revision_count = (response.revision_count or 0) + 1

        # Encrypt at rest
        if answer_text:
            handler = get_encryption_handler()
            encrypted = handler.encrypt(answer_text)
            response.answer_encrypted = encrypted
            response.last_answer_encrypted = encrypted  # keep for post-submission read-back

        db.responses.replace_one({'id': response.id}, response.to_dict(), upsert=True)

        # Update session counters only when status actually changes
        sess_data = db.sessions.find_one({'id': session_id})
        if sess_data and old_status != 'answered':
            session = ExamSession.from_dict(sess_data)
            session.answered_count = (session.answered_count or 0) + 1
            if old_status == 'skipped':
                session.skipped_count = max(0, (session.skipped_count or 0) - 1)
            elif old_status == 'unanswered':
                session.unanswered_count = max(0, (session.unanswered_count or 0) - 1)
            db.sessions.replace_one({'id': session.id}, session.to_dict())

        return response

    @staticmethod
    def skip_question(session_id, question_id):
        """Mark a question as skipped."""
        db = get_db()
        resp_data = db.responses.find_one({
            'session_id': session_id,
            'question_id': question_id
        })

        if resp_data:
            response = Response.from_dict(resp_data)
            if response.status != 'skipped':
                old_status = response.status
                response.status = 'skipped'
                db.responses.replace_one({'id': response.id}, response.to_dict())

                sess_data = db.sessions.find_one({'id': session_id})
                if sess_data:
                    session = ExamSession.from_dict(sess_data)
                    session.skipped_count = (session.skipped_count or 0) + 1
                    if old_status == 'answered':
                        session.answered_count = max(0, (session.answered_count or 0) - 1)
                    elif old_status == 'unanswered':
                        session.unanswered_count = max(0, (session.unanswered_count or 0) - 1)
                    db.sessions.replace_one({'id': session.id}, session.to_dict())
            return response
        return None

    @staticmethod
    def pause_session(session_id):
        """Record the time the session was paused."""
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)
        if session.status in ('completed', 'crashed'):
            return session
        session.status = 'paused'
        session.paused_at = datetime.now(timezone.utc)
        db.sessions.replace_one({'id': session.id}, session.to_dict())
        return session

    @staticmethod
    def resume_session(session_id):
        """Resume a paused session, accumulating the paused duration."""
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)
        if session.status != 'paused':
            return session

        if session.paused_at:
            delta = (datetime.now(timezone.utc) - session.paused_at).total_seconds()
            session.paused_duration_seconds = (session.paused_duration_seconds or 0) + int(delta)
            session.paused_at = None

        session.status = 'active'
        db.sessions.replace_one({'id': session.id}, session.to_dict())
        return session

    @staticmethod
    def auto_save(session_id):
        """Auto-save session state snapshot for crash recovery."""
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)

        responses = list(db.responses.find({'session_id': session_id}))
        snapshot = {
            'current_question_index': session.current_question_index,
            'time_remaining_seconds': session.time_remaining_seconds,
            'responses': [
                {
                    'question_id': r['question_id'],
                    'answer_text': r.get('answer_text'),
                    'status': r.get('status', 'unanswered'),
                    'confidence_score': r.get('confidence_score'),
                }
                for r in responses
            ],
        }

        session.state_snapshot = snapshot
        session.last_auto_save = datetime.now(timezone.utc)
        db.sessions.replace_one({'id': session.id}, session.to_dict())
        return snapshot

    @staticmethod
    def recover_session(session_id):
        """
        Recover session from crash.
        """
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)

        snapshot = session.state_snapshot
        if snapshot:
            session.current_question_index = snapshot.get('current_question_index', 0)
            session.time_remaining_seconds = snapshot.get('time_remaining_seconds')

            for resp_data in snapshot.get('responses', []):
                response_doc = db.responses.find_one({
                    'session_id': session_id,
                    'question_id': resp_data['question_id']
                })
                if response_doc:
                    response = Response.from_dict(response_doc)
                    response.answer_text = resp_data.get('answer_text')
                    response.status = resp_data.get('status', 'unanswered')
                    response.confidence_score = resp_data.get('confidence_score')
                    db.responses.replace_one({'id': response.id}, response.to_dict())

        session.status = 'active'
        session.paused_at = None  # clear any stale paused marker

        # Recount from live DB rows
        all_responses = list(db.responses.find({'session_id': session.id}))
        session.answered_count = sum(1 for r in all_responses if r.get('status') == 'answered')
        session.skipped_count = sum(1 for r in all_responses if r.get('status') == 'skipped')
        session.unanswered_count = sum(1 for r in all_responses if r.get('status') == 'unanswered')

        db.sessions.replace_one({'id': session.id}, session.to_dict())
        return session

    @staticmethod
    def update_progress(session_id, current_index=None, time_remaining=None):
        """Update current question index and time remaining (skips paused sessions)."""
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)

        if current_index is not None:
            session.current_question_index = current_index
        if time_remaining is not None and session.status != 'paused':
            session.time_remaining_seconds = time_remaining

        db.sessions.replace_one({'id': session.id}, session.to_dict())
        return session

    @staticmethod
    def complete_session(session_id):
        """Mark session as completed and scrub plain answers, keeping encrypted copies."""
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)

        session.status = 'completed'
        session.end_time = datetime.now(timezone.utc)
        db.sessions.replace_one({'id': session.id}, session.to_dict())

        handler = get_encryption_handler()
        responses = list(db.responses.find({'session_id': session_id}))
        for resp_data in responses:
            resp = Response.from_dict(resp_data)
            if resp.answer_text and not resp.answer_encrypted:
                resp.answer_encrypted = handler.encrypt(resp.answer_text)
            resp.answer_text = None
            db.responses.replace_one({'id': resp.id}, resp.to_dict())
            
        return session

    @staticmethod
    def get_progress(session_id):
        """Get detailed progress for a session."""
        db = get_db()
        sess_data = db.sessions.find_one({'id': session_id})
        if not sess_data: return None
        session = ExamSession.from_dict(sess_data)

        total = (
            (session.answered_count or 0)
            + (session.skipped_count or 0)
            + (session.unanswered_count or 0)
        )
        return {
            'session_id': session_id,
            'student_name': session.student_name,
            'current_question_index': session.current_question_index,
            'answered_count': session.answered_count or 0,
            'skipped_count': session.skipped_count or 0,
            'unanswered_count': session.unanswered_count or 0,
            'total_questions': total,
            'time_remaining_seconds': session.time_remaining_seconds,
            'paused_duration_seconds': session.paused_duration_seconds or 0,
            'status': session.status,
            'last_auto_save': session.last_auto_save.isoformat() if session.last_auto_save and hasattr(session.last_auto_save, 'isoformat') else session.last_auto_save,
        }

