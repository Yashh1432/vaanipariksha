"""
Progress Tracker — tracks answered, skipped, and unanswered question counts.
"""
from backend.models.response import Response


class ProgressTracker:
    """Tracks exam progress and generates status reports."""

    @staticmethod
    def get_counts(session_id):
        """Get answer status counts for a session."""
        responses = Response.query.filter_by(session_id=session_id).all()

        answered = sum(1 for r in responses if r.status == 'answered')
        skipped = sum(1 for r in responses if r.status == 'skipped')
        unanswered = sum(1 for r in responses if r.status == 'unanswered')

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
        responses = Response.query.filter_by(session_id=session_id).all()

        statuses = {}
        for r in responses:
            statuses[r.question_id] = {
                'status': r.status,
                'has_answer': r.answer_text is not None and r.answer_text != '',
                'confidence': r.confidence_score,
            }

        return statuses
