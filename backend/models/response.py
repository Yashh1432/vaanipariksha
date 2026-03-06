"""
Response model — represents a student's answer to a question.
"""
import uuid
from datetime import datetime, timezone

class Response:
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self._id = self.id
        self.session_id = kwargs.get('session_id')
        self.question_id = kwargs.get('question_id')

        self.answer_text = kwargs.get('answer_text')
        self.answer_encrypted = kwargs.get('answer_encrypted')
        self.last_answer_encrypted = kwargs.get('last_answer_encrypted')

        self.confidence_score = kwargs.get('confidence_score')
        self.is_confirmed = kwargs.get('is_confirmed', False)
        self.status = kwargs.get('status', 'unanswered')

        self.attempt_count = kwargs.get('attempt_count', 0)
        self.revision_count = kwargs.get('revision_count', 0)

        self.created_at = kwargs.get('created_at', datetime.now(timezone.utc))
        self.updated_at = kwargs.get('updated_at', datetime.now(timezone.utc))

    @classmethod
    def from_dict(cls, data):
        if not data: return None
        return cls(**data)

    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'question_id': self.question_id,
            'answer_text': self.answer_text,
            'confidence_score': self.confidence_score,
            'is_confirmed': self.is_confirmed,
            'status': self.status,
            'attempt_count': self.attempt_count,
            'revision_count': self.revision_count,
            'updated_at': self.updated_at.isoformat() if hasattr(self.updated_at, 'isoformat') else self.updated_at,
        }

