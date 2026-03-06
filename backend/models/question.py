"""
Question model — represents a parsed question from an exam PDF.
"""
import uuid
import json
from datetime import datetime, timezone

class Question:
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self._id = self.id
        self.exam_id = kwargs.get('exam_id')

        self.question_number = kwargs.get('question_number')
        self.question_order_index = kwargs.get('question_order_index', 0)

        self.question_text = kwargs.get('question_text')
        self.question_type = kwargs.get('question_type')

        self.marks = kwargs.get('marks')

        self.parent_question_id = kwargs.get('parent_question_id')
        self.sub_label = kwargs.get('sub_label')

        self.options_json = kwargs.get('options_json')
        if 'options' in kwargs:
            self.options = kwargs['options']
            
        self.correct_answer = kwargs.get('correct_answer')

        self.page_number = kwargs.get('page_number')
        self.position_json = kwargs.get('position_json')
        if 'position' in kwargs:
            self.position = kwargs['position']

        self.created_at = kwargs.get('created_at', datetime.now(timezone.utc))

        # These are usually populated by queries or left empty
        self.sub_questions = kwargs.get('sub_questions', [])

    @property
    def options(self):
        if self.options_json:
            return json.loads(self.options_json) if isinstance(self.options_json, str) else self.options_json
        return []

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(value) if value else None

    @property
    def position(self):
        if self.position_json:
            return json.loads(self.position_json) if isinstance(self.position_json, str) else self.position_json
        return None

    @position.setter
    def position(self, value):
        self.position_json = json.dumps(value) if value else None

    @classmethod
    def from_dict(cls, data):
        if not data: return None
        return cls(**data)

    def to_dict(self, include_correct_answer=False):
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
            'sub_questions': [sq.to_dict() if hasattr(sq, 'to_dict') else sq for sq in self.sub_questions],
            'page_number': self.page_number,
        }
        if include_correct_answer:
            data['correct_answer'] = self.correct_answer
        return data

