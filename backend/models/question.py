"""
Question model — represents a parsed question from an exam PDF.
"""
import uuid
import json
from datetime import datetime, timezone
from backend.database.db import db


class Question(db.Model):
    __tablename__ = 'questions'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_id = db.Column(db.String(36), db.ForeignKey('exams.id'), nullable=False, index=True)

    # question_number is human-facing (from the PDF: "1", "2" …)
    question_number = db.Column(db.Integer, nullable=False)
    # question_order_index is the absolute insertion order (0-based) for deterministic sorting.
    # For top-level questions it mirrors question_number; for sub-questions it encodes position.
    question_order_index = db.Column(db.Integer, nullable=False, default=0)

    question_text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(20), nullable=False)
    # question_type values: mcq | fill_blank | true_false | short_answer | long_answer

    marks = db.Column(db.Integer, nullable=True)

    parent_question_id = db.Column(db.String(36), db.ForeignKey('questions.id'), nullable=True)
    sub_label = db.Column(db.String(10), nullable=True)   # e.g. "a", "b", "i", "ii"

    # MCQ-specific: stores [{"label": "A", "text": "..."}, ...]
    options_json = db.Column(db.Text, nullable=True)
    # Correct answer key — for MCQ this is the option label ("A"/"B"…),
    # remaining types can store model/expected answer for reference (faculty use only, NOT exposed to students).
    correct_answer = db.Column(db.Text, nullable=True)

    # Position metadata from PDF extraction for accurate answer PDF re-construction
    page_number = db.Column(db.Integer, nullable=True)
    position_json = db.Column(db.Text, nullable=True)  # JSON {x, y, width, height}

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    sub_questions = db.relationship(
        'Question',
        backref=db.backref('parent', remote_side=[id]),
        lazy=True,
        cascade='all, delete-orphan',
        order_by='Question.question_order_index',
    )
    responses = db.relationship('Response', backref='question', lazy=True, cascade='all, delete-orphan')

    # ---- Property helpers ----

    @property
    def options(self):
        if self.options_json:
            return json.loads(self.options_json)
        return []

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(value) if value else None

    @property
    def position(self):
        if self.position_json:
            return json.loads(self.position_json)
        return None

    @position.setter
    def position(self, value):
        self.position_json = json.dumps(value) if value else None

    def to_dict(self, include_correct_answer=False):
        """
        Serialise to dict.  By default `correct_answer` is OMITTED to prevent
        accidental exposure via the student-facing API.
        Pass include_correct_answer=True only from admin/internal paths.
        """
        data = {
            'id': self.id,
            'exam_id': self.exam_id,
            'question_number': self.question_number,
            'question_order_index': self.question_order_index,
            'question_text': self.question_text,
            'question_type': self.question_type,
            'marks': self.marks,
            'options': self.options,
            'sub_label': self.sub_label,
            'sub_questions': [sq.to_dict() for sq in self.sub_questions],
            'page_number': self.page_number,
        }
        if include_correct_answer:
            data['correct_answer'] = self.correct_answer
        return data
