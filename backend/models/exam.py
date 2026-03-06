"""
Exam model — represents an uploaded examination paper.
"""
import uuid
from datetime import datetime, timezone

class Exam:
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self._id = self.id
        self.title = kwargs.get('title', 'Untitled Exam')
        self.description = kwargs.get('description')
        self.subject_code = kwargs.get('subject_code')
        self.original_filename = kwargs.get('original_filename', '')
        self.file_path = kwargs.get('file_path', '')
        self.total_questions = kwargs.get('total_questions', 0)
        self.total_marks = kwargs.get('total_marks')
        self.duration_minutes = kwargs.get('duration_minutes', 60)
        self.status = kwargs.get('status', 'parsed')

        self.parsed_at = kwargs.get('parsed_at')
        self.created_at = kwargs.get('created_at', datetime.now(timezone.utc))
        self.updated_at = kwargs.get('updated_at', datetime.now(timezone.utc))

    @classmethod
    def from_dict(cls, data):
        if not data: return None
        return cls(**data)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'subject_code': self.subject_code,
            'original_filename': self.original_filename,
            'file_path': self.file_path,
            'total_questions': self.total_questions,
            'total_marks': self.total_marks,
            'duration_minutes': self.duration_minutes,
            'status': self.status,
            'parsed_at': self.parsed_at.isoformat() if hasattr(self.parsed_at, 'isoformat') else self.parsed_at,
            'created_at': self.created_at.isoformat() if hasattr(self.created_at, 'isoformat') else self.created_at,
            'updated_at': self.updated_at.isoformat() if hasattr(self.updated_at, 'isoformat') else self.updated_at,
        }
