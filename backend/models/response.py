"""
Response model — represents a student's answer to a question.
"""
import uuid
from datetime import datetime, timezone
from backend.database.db import db


class Response(db.Model):
    __tablename__ = 'responses'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = db.Column(db.String(36), db.ForeignKey('sessions.id'), nullable=False, index=True)
    question_id = db.Column(db.String(36), db.ForeignKey('questions.id'), nullable=False, index=True)

    # Plain-text answer — used during the active session for read-back and auto-save.
    # Scrubbed to NULL after submission; only encrypted version is retained at rest.
    answer_text = db.Column(db.Text, nullable=True)
    # AES-encrypted version of the answer (always kept)
    answer_encrypted = db.Column(db.Text, nullable=True)

    # last_answer_text preserves the most recent plain-text for read-back even after
    # answer_text is scrubbed — encrypted separately and decrypted on demand.
    last_answer_encrypted = db.Column(db.Text, nullable=True)

    confidence_score = db.Column(db.Float, nullable=True)
    is_confirmed = db.Column(db.Boolean, default=False, nullable=False)
    status = db.Column(db.String(20), default='unanswered', nullable=False)
    # status values: unanswered | answered | skipped

    # How many times the student re-recorded / revised this answer
    attempt_count = db.Column(db.Integer, default=0, nullable=False)
    # revision_count specifically tracks save-over-existing-answer events
    revision_count = db.Column(db.Integer, default=0, nullable=False)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Unique constraint: one response row per question per session — enforced at DB level
    __table_args__ = (
        db.UniqueConstraint('session_id', 'question_id', name='uq_session_question'),
        db.Index('ix_responses_session_status', 'session_id', 'status'),  # fast progress aggregation
    )

    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'question_id': self.question_id,
            'answer_text': self.answer_text,   # None after submission
            'confidence_score': self.confidence_score,
            'is_confirmed': self.is_confirmed,
            'status': self.status,
            'attempt_count': self.attempt_count,
            'revision_count': self.revision_count,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
