"""
Exam model — represents an uploaded examination paper.
"""
import uuid
from datetime import datetime, timezone
from backend.database.db import db


class Exam(db.Model):
    __tablename__ = 'exams'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False, default='Untitled Exam')
    description = db.Column(db.Text, nullable=True)          # Optional exam description / instructions
    subject_code = db.Column(db.String(50), nullable=True)   # e.g. "CS101", "MATH202"
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    total_questions = db.Column(db.Integer, default=0)
    total_marks = db.Column(db.Integer, nullable=True)
    duration_minutes = db.Column(db.Integer, default=60, nullable=False)
    status = db.Column(db.String(20), default='parsed', nullable=False)
    # status lifecycle: uploaded → parsing → parsed → error

    parsed_at = db.Column(db.DateTime, nullable=True)        # When parsing completed successfully
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    questions = db.relationship('Question', backref='exam', lazy=True, cascade='all, delete-orphan',
                                order_by='Question.question_order_index')
    sessions = db.relationship('ExamSession', backref='exam', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'subject_code': self.subject_code,
            'original_filename': self.original_filename,
            'total_questions': self.total_questions,
            'total_marks': self.total_marks,
            'duration_minutes': self.duration_minutes,
            'status': self.status,
            'parsed_at': self.parsed_at.isoformat() if self.parsed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
