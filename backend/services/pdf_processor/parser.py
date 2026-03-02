"""
Question Parser — detects question boundaries, classifies types, and extracts sub-questions.
"""
import re


# Patterns for question detection
QUESTION_PATTERNS = [
    # "Q1.", "Q.1.", "Question 1.", "1.", "1)", "Q1)"
    re.compile(r'^(?:Q(?:uestion)?\.?\s*)?(\d+)\s*[.)]\s*(.+)', re.IGNORECASE),
    # "Q1:" or "Question 1:"
    re.compile(r'^(?:Q(?:uestion)?\.?\s*)?(\d+)\s*:\s*(.+)', re.IGNORECASE),
]

# Sub-question patterns: (a), a., (i), i., a), etc.
SUB_QUESTION_PATTERNS = [
    re.compile(r'^\s*\(?\s*([a-z])\s*[.)]\s*(.+)', re.IGNORECASE),
    re.compile(r'^\s*\(?\s*(i{1,3}|iv|v|vi{0,3})\s*[.)]\s*(.+)', re.IGNORECASE),
]

# MCQ option patterns: A), a), (A), A., etc.
OPTION_PATTERNS = [
    re.compile(r'^\s*\(?\s*([A-Da-d])\s*[.)]\s*(.+)'),
]

# Question type keywords
TRUE_FALSE_KEYWORDS = [
    'true or false', 'true/false', 'state whether true or false',
    'mark true or false', 'write true or false', 'state true or false',
]

FILL_BLANK_KEYWORDS = [
    'fill in the blank', 'fill in the blanks', 'fill the blank',
    '________', '______', '_____', '____', '___',
]


def parse_questions(pages_data):
    """
    Parse extracted page text into structured questions.

    Args:
        pages_data: list of dicts from extractor [{'page': int, 'text': str}, ...]

    Returns:
        list of question dicts with structure:
        {
            'number': int,
            'text': str,
            'type': str,
            'options': list (for MCQ),
            'sub_questions': list,
            'page': int,
            'marks': int or None
        }
    """
    # Combine all text with page references
    all_lines = []
    for page_data in pages_data:
        for line in page_data['text'].split('\n'):
            stripped = line.strip()
            if stripped:
                all_lines.append({
                    'text': stripped,
                    'page': page_data['page']
                })

    # Detect question boundaries
    raw_questions = _detect_question_boundaries(all_lines)

    # Classify and structure each question
    structured_questions = []
    for rq in raw_questions:
        question = _structure_question(rq)
        structured_questions.append(question)

    return structured_questions


def _detect_question_boundaries(lines):
    """
    Detect where each question starts and collect its content lines.

    Returns:
        list of raw question dicts with 'number', 'first_line', 'lines', 'page'
    """
    questions = []
    current_question = None

    for line_data in lines:
        line_text = line_data['text']
        page = line_data['page']

        # Try to match a question start
        match = None
        for pattern in QUESTION_PATTERNS:
            match = pattern.match(line_text)
            if match:
                break

        if match:
            # Save previous question
            if current_question:
                questions.append(current_question)

            q_num = int(match.group(1))
            q_text = match.group(2).strip()

            current_question = {
                'number': q_num,
                'first_line': q_text,
                'lines': [q_text],
                'page': page,
            }
        elif current_question:
            current_question['lines'].append(line_text)

    # Don't forget the last question
    if current_question:
        questions.append(current_question)

    return questions


def _structure_question(raw_question):
    """
    Structure a raw question: classify type, extract options, detect sub-questions.
    """
    lines = raw_question['lines']
    full_text = '\n'.join(lines)

    # Extract marks if present (e.g., "[5 marks]", "(2 marks)", "marks: 5")
    marks = _extract_marks(full_text)

    # Detect question type
    q_type = _classify_question_type(full_text, lines)

    # Extract options for MCQ
    options = []
    question_text_lines = []
    if q_type == 'mcq':
        options, question_text_lines = _extract_mcq_options(lines)
    else:
        question_text_lines = lines

    # Detect sub-questions
    sub_questions = _extract_sub_questions(lines)

    # Build clean question text (excluding options and sub-question parts)
    if options:
        clean_text = '\n'.join(question_text_lines).strip()
    elif sub_questions:
        # For questions with sub-parts, keep the main question text
        clean_text = lines[0] if lines else full_text
    else:
        clean_text = full_text

    # Remove marks notation from text
    clean_text = re.sub(r'\[?\(?\d+\s*marks?\)?\]?', '', clean_text, flags=re.IGNORECASE).strip()

    return {
        'number': raw_question['number'],
        'text': clean_text,
        'type': q_type,
        'options': options,
        'sub_questions': sub_questions,
        'page': raw_question['page'],
        'marks': marks,
    }


def _classify_question_type(text, lines):
    """Classify question type based on content analysis."""
    text_lower = text.lower()

    # Check True/False
    for kw in TRUE_FALSE_KEYWORDS:
        if kw in text_lower:
            return 'true_false'

    # Check Fill in the Blanks
    for kw in FILL_BLANK_KEYWORDS:
        if kw in text_lower:
            return 'fill_blank'

    # Check MCQ (has options A/B/C/D)
    option_count = 0
    for line in lines:
        for pattern in OPTION_PATTERNS:
            if pattern.match(line.strip()):
                option_count += 1
                break
    if option_count >= 2:
        return 'mcq'

    # Check answer length hints
    if any(kw in text_lower for kw in ['in one word', 'in a sentence', 'briefly', 'short answer', 'in short']):
        return 'short_answer'

    if any(kw in text_lower for kw in ['explain', 'describe', 'discuss', 'elaborate', 'write an essay',
                                        'long answer', 'in detail', 'write in detail']):
        return 'long_answer'

    # Default: short answer
    word_count = len(text.split())
    if word_count > 50:
        return 'long_answer'
    return 'short_answer'


def _extract_mcq_options(lines):
    """Extract MCQ options and separate question text from options."""
    options = []
    question_lines = []
    in_options = False

    for line in lines:
        matched = False
        for pattern in OPTION_PATTERNS:
            match = pattern.match(line.strip())
            if match:
                options.append({
                    'label': match.group(1).upper(),
                    'text': match.group(2).strip()
                })
                in_options = True
                matched = True
                break

        if not matched:
            if not in_options:
                question_lines.append(line)
            else:
                # Continuation of an option
                if options:
                    options[-1]['text'] += ' ' + line.strip()

    return options, question_lines


def _extract_sub_questions(lines):
    """Extract sub-questions (a, b, i, ii, etc.)."""
    sub_questions = []

    for line in lines:
        for pattern in SUB_QUESTION_PATTERNS:
            match = pattern.match(line)
            if match:
                sub_label = match.group(1).lower()
                sub_text = match.group(2).strip()

                # Don't confuse MCQ options with sub-questions
                if len(sub_label) == 1 and sub_label in 'abcd':
                    # Could be an option — skip if very short
                    if len(sub_text.split()) < 3:
                        continue

                sub_questions.append({
                    'label': sub_label,
                    'text': sub_text,
                    'type': 'short_answer',  # Default for sub-questions
                })
                break

    return sub_questions


def _extract_marks(text):
    """Extract marks from question text."""
    patterns = [
        re.compile(r'\[(\d+)\s*marks?\]', re.IGNORECASE),
        re.compile(r'\((\d+)\s*marks?\)', re.IGNORECASE),
        re.compile(r'marks?\s*:\s*(\d+)', re.IGNORECASE),
        re.compile(r'(\d+)\s*marks?', re.IGNORECASE),
    ]

    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return int(match.group(1))

    return None
