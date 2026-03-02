"""
ExamSession model — represents a student's exam session.
"""
import uuid
import json
from datetime import datetime, timezone
from backend.database.db import db


class ExamSession(db.Model):
    __tablename__ = 'sessions'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_id = db.Column(db.String(36), db.ForeignKey('exams.id'), nullable=False, index=True)

    student_name = db.Column(db.String(255), nullable=False, default='Student')
    # student_id can be a roll number / institutional ID for de-duplication
    student_id = db.Column(db.String(100), nullable=True, index=True)

    current_question_index = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='active', nullable=False)
    # status lifecycle: active → paused → active → completed | crashed

    start_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    end_time = db.Column(db.DateTime, nullable=True)

    # Pause tracking — kept so the timer is accurate after resume
    paused_at = db.Column(db.DateTime, nullable=True)
    paused_duration_seconds = db.Column(db.Integer, default=0)  # cumulative paused time

    time_remaining_seconds = db.Column(db.Integer, nullable=True)
    tts_rate = db.Column(db.Integer, default=150)

    # Progress counters (cached for fast API response; always re-synced from DB on recovery)
    answered_count = db.Column(db.Integer, default=0)
    skipped_count = db.Column(db.Integer, default=0)
    unanswered_count = db.Column(db.Integer, default=0)

    # Session state snapshot for crash recovery (JSON)
    state_snapshot_json = db.Column(db.Text, nullable=True)

    # Generated PDF
    generated_pdf_path = db.Column(db.String(512), nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    last_auto_save = db.Column(db.DateTime, nullable=True)

    # Relationships
    responses = db.relationship('Response', backref='session', lazy=True, cascade='all, delete-orphan')

    @property
    def state_snapshot(self):
        if self.state_snapshot_json:
            return json.loads(self.state_snapshot_json)
        return None

    @state_snapshot.setter
    def state_snapshot(self, value):
        self.state_snapshot_json = json.dumps(value) if value else None

    def recalculate_counters(self):
        """
        Recalculate answered / skipped / unanswered from the live Response rows.
        Call this after crash-recovery to guarantee counter accuracy instead of
        trusting the potentially stale snapshot values.
        """
        from backend.models.response import Response  # local import to avoid circular dep
        all_responses = Response.query.filter_by(session_id=self.id).all()
        self.answered_count = sum(1 for r in all_responses if r.status == 'answered')
        self.skipped_count = sum(1 for r in all_responses if r.status == 'skipped')
        self.unanswered_count = sum(1 for r in all_responses if r.status == 'unanswered')

    def to_dict(self):
        return {
            'id': self.id,
            'exam_id': self.exam_id,
            'student_name': self.student_name,
            'student_id': self.student_id,
            'current_question_index': self.current_question_index,
            'status': self.status,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'time_remaining_seconds': self.time_remaining_seconds,
            'paused_duration_seconds': self.paused_duration_seconds or 0,
            'tts_rate': self.tts_rate,
            'answered_count': self.answered_count or 0,
            'skipped_count': self.skipped_count or 0,
            'unanswered_count': self.unanswered_count or 0,
            'generated_pdf_path': self.generated_pdf_path,
            'last_auto_save': self.last_auto_save.isoformat() if self.last_auto_save else None,
        }
