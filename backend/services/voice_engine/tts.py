"""
TTS Engine — pyttsx3 wrapper for offline text-to-speech (server-side/CLI mode).
"""


class TTSEngine:
    """Text-to-Speech engine using pyttsx3 for offline operation."""

    def __init__(self, rate=150):
        self._engine = None
        self._rate = rate

    def _get_engine(self):
        """Lazy-initialize pyttsx3 engine."""
        if self._engine is None:
            try:
                import pyttsx3
                self._engine = pyttsx3.init()
                self._engine.setProperty('rate', self._rate)
            except Exception:
                self._engine = None
        return self._engine

    def speak(self, text):
        """Speak the given text."""
        engine = self._get_engine()
        if engine:
            engine.say(text)
            engine.runAndWait()

    def set_rate(self, rate):
        """Set speech rate (words per minute). Range: 75-300."""
        self._rate = max(75, min(300, rate))
        engine = self._get_engine()
        if engine:
            engine.setProperty('rate', self._rate)

    def get_rate(self):
        """Get current speech rate."""
        return self._rate

    def format_question_for_speech(self, question):
        """
        Format a question for context-aware speech output.
        Adds pauses between MCQ options, sub-parts, etc.

        Args:
            question: dict with 'text', 'type', 'options', 'sub_questions'

        Returns:
            str: Formatted text for speech
        """
        parts = []
        q_text = question.get('text', '')
        q_type = question.get('type', 'short_answer')
        q_num = question.get('question_number', question.get('number', ''))

        # Add question number
        parts.append(f"Question {q_num}.")

        # Add question type hint
        type_labels = {
            'mcq': 'Multiple choice.',
            'true_false': 'True or False.',
            'fill_blank': 'Fill in the blank.',
            'short_answer': 'Short answer.',
            'long_answer': 'Long answer.',
        }
        if q_type in type_labels:
            parts.append(type_labels[q_type])

        # Add question text
        parts.append(q_text)

        # Add MCQ options with pauses
        options = question.get('options', [])
        if options:
            parts.append('Options are:')
            for opt in options:
                label = opt.get('label', '')
                text = opt.get('text', '')
                parts.append(f"Option {label}. {text}.")

        # Add sub-question indication
        sub_questions = question.get('sub_questions', [])
        if sub_questions:
            parts.append(f'This question has {len(sub_questions)} parts.')
            for sq in sub_questions:
                label = sq.get('label', '')
                text = sq.get('text', '')
                parts.append(f"Part {label}. {text}.")

        return ' ... '.join(parts)
