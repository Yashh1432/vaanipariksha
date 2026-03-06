"""
ExamSession model — represents a student's exam session.
"""
import uuid
import json
from datetime import datetime, timezone

class ExamSession:
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self._id = self.id
        self.exam_id = kwargs.get('exam_id')

        self.student_name = kwargs.get('student_name', 'Student')
        self.student_id = kwargs.get('student_id')

        self.current_question_index = kwargs.get('current_question_index', 0)
        self.status = kwargs.get('status', 'active')

        self.start_time = kwargs.get('start_time', datetime.now(timezone.utc))
        self.end_time = kwargs.get('end_time')

        self.paused_at = kwargs.get('paused_at')
        self.paused_duration_seconds = kwargs.get('paused_duration_seconds', 0)

        self.time_remaining_seconds = kwargs.get('time_remaining_seconds')
        self.tts_rate = kwargs.get('tts_rate', 150)

        self.answered_count = kwargs.get('answered_count', 0)
        self.skipped_count = kwargs.get('skipped_count', 0)
        self.unanswered_count = kwargs.get('unanswered_count', 0)

        self.state_snapshot_json = kwargs.get('state_snapshot_json')
        if 'state_snapshot' in kwargs:
            self.state_snapshot = kwargs['state_snapshot']

        self.generated_pdf_path = kwargs.get('generated_pdf_path')

        self.created_at = kwargs.get('created_at', datetime.now(timezone.utc))
        self.updated_at = kwargs.get('updated_at', datetime.now(timezone.utc))
        self.last_auto_save = kwargs.get('last_auto_save')

    @property
    def state_snapshot(self):
        if self.state_snapshot_json:
            return json.loads(self.state_snapshot_json) if isinstance(self.state_snapshot_json, str) else self.state_snapshot_json
        return None

    @state_snapshot.setter
    def state_snapshot(self, value):
        self.state_snapshot_json = json.dumps(value) if value else None

    @classmethod
    def from_dict(cls, data):
        if not data: return None
        return cls(**data)

    def to_dict(self):
        return {
            'id': self.id,
            'exam_id': self.exam_id,
            'student_name': self.student_name,
            'student_id': self.student_id,
            'current_question_index': self.current_question_index,
            'status': self.status,
            'start_time': self.start_time.isoformat() if hasattr(self.start_time, 'isoformat') else self.start_time,
            'end_time': self.end_time.isoformat() if hasattr(self.end_time, 'isoformat') else self.end_time,
            'time_remaining_seconds': self.time_remaining_seconds,
            'paused_duration_seconds': self.paused_duration_seconds or 0,
            'tts_rate': self.tts_rate,
            'answered_count': self.answered_count or 0,
            'skipped_count': self.skipped_count or 0,
            'unanswered_count': self.unanswered_count or 0,
            'generated_pdf_path': self.generated_pdf_path,
            'last_auto_save': self.last_auto_save.isoformat() if hasattr(self.last_auto_save, 'isoformat') else self.last_auto_save,
        }

