"""
Session State Manager — handles session lifecycle, auto-save, and crash recovery.
"""
from datetime import datetime, timezone
from backend.database.db import db
from backend.models.session import ExamSession
from backend.models.response import Response
from backend.models.question import Question
from backend.services.security.encryption import get_encryption_handler


class SessionManager:
    """Manages exam session state, auto-save, and crash recovery."""

    @staticmethod
    def create_session(exam_id, student_name='Student', student_id=None, duration_minutes=60):
        """Create a new exam session."""
        exam_questions = Question.query.filter_by(
            exam_id=exam_id, parent_question_id=None
        ).count()

        session = ExamSession(
            exam_id=exam_id,
            student_name=student_name,
            student_id=student_id,
            current_question_index=0,
            status='active',
            time_remaining_seconds=duration_minutes * 60,
            unanswered_count=exam_questions,
        )
        db.session.add(session)

        # Pre-create one Response row per top-level question for deterministic querying
        questions = Question.query.filter_by(
            exam_id=exam_id, parent_question_id=None
        ).order_by(Question.question_order_index).all()

        for q in questions:
            resp = Response(
                session_id=session.id,
                question_id=q.id,
                status='unanswered',
            )
            db.session.add(resp)

        db.session.commit()
        return session

    @staticmethod
    def save_answer(session_id, question_id, answer_text, confidence=1.0, confirmed=True):
        """Save or update an answer for a question."""
        response = Response.query.filter_by(
            session_id=session_id,
            question_id=question_id
        ).first()

        if not response:
            response = Response(session_id=session_id, question_id=question_id)
            db.session.add(response)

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

        # Update session counters only when status actually changes
        session = ExamSession.query.get(session_id)
        if session and old_status != 'answered':
            session.answered_count = (session.answered_count or 0) + 1
            if old_status == 'skipped':
                session.skipped_count = max(0, (session.skipped_count or 0) - 1)
            elif old_status == 'unanswered':
                session.unanswered_count = max(0, (session.unanswered_count or 0) - 1)

        db.session.commit()
        return response

    @staticmethod
    def skip_question(session_id, question_id):
        """Mark a question as skipped."""
        response = Response.query.filter_by(
            session_id=session_id,
            question_id=question_id
        ).first()

        if response and response.status != 'skipped':
            old_status = response.status
            response.status = 'skipped'

            session = ExamSession.query.get(session_id)
            if session:
                session.skipped_count = (session.skipped_count or 0) + 1
                if old_status == 'answered':
                    session.answered_count = max(0, (session.answered_count or 0) - 1)
                elif old_status == 'unanswered':
                    session.unanswered_count = max(0, (session.unanswered_count or 0) - 1)

            db.session.commit()
        return response

    @staticmethod
    def pause_session(session_id):
        """Record the time the session was paused."""
        session = ExamSession.query.get(session_id)
        if not session or session.status in ('completed', 'crashed'):
            return session
        session.status = 'paused'
        session.paused_at = datetime.now(timezone.utc)
        db.session.commit()
        return session

    @staticmethod
    def resume_session(session_id):
        """Resume a paused session, accumulating the paused duration."""
        session = ExamSession.query.get(session_id)
        if not session or session.status != 'paused':
            return session

        if session.paused_at:
            delta = (datetime.now(timezone.utc) - session.paused_at).total_seconds()
            session.paused_duration_seconds = (session.paused_duration_seconds or 0) + int(delta)
            session.paused_at = None

        session.status = 'active'
        db.session.commit()
        return session

    @staticmethod
    def auto_save(session_id):
        """Auto-save session state snapshot for crash recovery."""
        session = ExamSession.query.get(session_id)
        if not session:
            return None

        responses = Response.query.filter_by(session_id=session_id).all()
        snapshot = {
            'current_question_index': session.current_question_index,
            'time_remaining_seconds': session.time_remaining_seconds,
            'responses': [
                {
                    'question_id': r.question_id,
                    'answer_text': r.answer_text,
                    'status': r.status,
                    'confidence_score': r.confidence_score,
                }
                for r in responses
            ],
        }

        session.state_snapshot = snapshot
        session.last_auto_save = datetime.now(timezone.utc)
        db.session.commit()
        return snapshot

    @staticmethod
    def recover_session(session_id):
        """
        Recover session from crash.

        Counters are re-derived from the live Response rows (not from the
        potentially stale snapshot) to guarantee accuracy.
        """
        session = ExamSession.query.get(session_id)
        if not session:
            return None

        snapshot = session.state_snapshot
        if snapshot:
            session.current_question_index = snapshot.get('current_question_index', 0)
            session.time_remaining_seconds = snapshot.get('time_remaining_seconds')

            # Restore answer text from snapshot (encrypted copies are already in DB)
            for resp_data in snapshot.get('responses', []):
                response = Response.query.filter_by(
                    session_id=session_id,
                    question_id=resp_data['question_id']
                ).first()
                if response:
                    response.answer_text = resp_data.get('answer_text')
                    response.status = resp_data.get('status', 'unanswered')
                    response.confidence_score = resp_data.get('confidence_score')

        session.status = 'active'
        session.paused_at = None  # clear any stale paused marker

        # ── KEY FIX: recount from live DB rows, not from snapshot ──
        session.recalculate_counters()

        db.session.commit()
        return session

    @staticmethod
    def update_progress(session_id, current_index=None, time_remaining=None):
        """Update current question index and time remaining (skips paused sessions)."""
        session = ExamSession.query.get(session_id)
        if not session:
            return None

        if current_index is not None:
            session.current_question_index = current_index
        if time_remaining is not None and session.status != 'paused':
            session.time_remaining_seconds = time_remaining

        db.session.commit()
        return session

    @staticmethod
    def complete_session(session_id):
        """Mark session as completed and scrub plain answers, keeping encrypted copies."""
        session = ExamSession.query.get(session_id)
        if not session:
            return None

        session.status = 'completed'
        session.end_time = datetime.now(timezone.utc)

        handler = get_encryption_handler()
        responses = Response.query.filter_by(session_id=session_id).all()
        for resp in responses:
            if resp.answer_text and not resp.answer_encrypted:
                resp.answer_encrypted = handler.encrypt(resp.answer_text)
            # Scrub plain text from DB after submission
            resp.answer_text = None

        db.session.commit()
        return session

    @staticmethod
    def get_progress(session_id):
        """Get detailed progress for a session."""
        session = ExamSession.query.get(session_id)
        if not session:
            return None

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
            'last_auto_save': session.last_auto_save.isoformat() if session.last_auto_save else None,
        }
