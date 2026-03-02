"""
Layout Mapper — maps answers to their corresponding question positions.
"""
from backend.services.security.encryption import get_encryption_handler


def map_answers_to_questions(questions, responses):
    """
    Create a mapping of question IDs to answer text.

    Args:
        questions: list of Question model objects
        responses: list of Response model objects

    Returns:
        dict: {question_id: answer_text}
    """
    response_map = {}
    handler = get_encryption_handler()

    for r in responses:
        if r.status == 'answered':
            # Prefer plain text when available (during active session),
            # otherwise fall back to decrypting the encrypted value.
            text = r.answer_text
            if not text and r.answer_encrypted:
                text = handler.decrypt(r.answer_encrypted)

            response_map[r.question_id] = text or None
        else:
            response_map[r.question_id] = None  # Will show "Not Answered"

    return response_map


def prepare_exam_data(exam, questions):
    """
    Prepare exam data structure for PDF generation.

    Args:
        exam: Exam model object
        questions: list of Question model objects (top-level only)

    Returns:
        dict with exam info and structured questions
    """
    exam_data = {
        'title': exam.title,
        'description': exam.description,
        'subject_code': exam.subject_code,
        'total_questions': exam.total_questions,
        'total_marks': exam.total_marks,
        'duration_minutes': exam.duration_minutes,
        'questions': []
    }

    for q in questions:
        q_dict = q.to_dict()
        # Include sub-questions with their IDs for answer mapping
        sub_qs = []
        for sq in q.sub_questions:
            sub_qs.append(sq.to_dict())
        q_dict['sub_questions'] = sub_qs
        exam_data['questions'].append(q_dict)

    return exam_data
