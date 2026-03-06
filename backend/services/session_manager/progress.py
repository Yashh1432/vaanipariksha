"""
Progress Tracker — tracks answered, skipped, and unanswered question counts.
"""
from backend.models.response import Response
from backend.database.db import get_db


class ProgressTracker:
    """Tracks exam progress and generates status reports."""

    @staticmethod
    def get_counts(session_id):
        """Get answer status counts for a session."""
        db = get_db()
        responses = list(db.responses.find({'session_id': session_id}))

        answered = sum(1 for r in responses if r.get('status') == 'answered')
        skipped = sum(1 for r in responses if r.get('status') == 'skipped')
        unanswered = sum(1 for r in responses if r.get('status') == 'unanswered')

        return {
            'answered': answered,
            'skipped': skipped,
            'unanswered': unanswered,
            'total': len(responses),
        }

    @staticmethod
    def generate_status_message(session_id, time_remaining_seconds=None):
        """Generate a voice-friendly status message."""
        counts = ProgressTracker.get_counts(session_id)

        msg = (f"You have answered {counts['answered']} out of {counts['total']} questions. "
               f"{counts['skipped']} are skipped. "
               f"{counts['unanswered']} are unanswered.")

        if time_remaining_seconds is not None:
            minutes = time_remaining_seconds // 60
            msg += f" {minutes} minutes remaining."

        return msg

    @staticmethod
    def get_question_statuses(session_id):
        """Get status of each question in order."""
        db = get_db()
        responses = list(db.responses.find({'session_id': session_id}))

        statuses = {}
        for r in responses:
            statuses[r['question_id']] = {
                'status': r.get('status', 'unanswered'),
                'has_answer': r.get('answer_text') is not None and r.get('answer_text') != '',
                'confidence': r.get('confidence_score'),
            }

        return statuses

