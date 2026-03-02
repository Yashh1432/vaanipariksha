"""
Command Processor — processes classified voice commands and returns actions.
"""
from backend.services.voice_engine.intent import classify_intent


class CommandProcessor:
    """Processes voice commands and returns structured actions for the exam session."""

    def __init__(self):
        self.confirmation_pending = False
        self.pending_answer = None

    def process(self, text, session_state, confidence=1.0, confidence_threshold=0.7):
        """
        Process a voice command or answer.

        Args:
            text: Recognized speech text
            session_state: dict with current session info
            confidence: Speech recognition confidence score
            confidence_threshold: Minimum confidence to auto-accept

        Returns:
            dict: Action result with 'action', 'message', 'data'
        """
        context = 'confirming' if self.confirmation_pending else 'normal'
        intent = classify_intent(text, context=context)

        # Handle confirmation flow
        if self.confirmation_pending:
            return self._handle_confirmation(intent)

        # Handle based on intent type
        if intent['type'] == 'navigation':
            return self._handle_navigation(intent, session_state)
        elif intent['type'] == 'control':
            return self._handle_control(intent, session_state)
        elif intent['type'] == 'answer':
            return self._handle_answer(intent, session_state, confidence, confidence_threshold)
        else:
            return {
                'action': 'error',
                'message': 'I did not understand that. Please try again.',
                'data': {}
            }

    def _handle_navigation(self, intent, session_state):
        """Handle navigation commands."""
        action = intent['action']
        total = session_state.get('total_questions', 0)
        current = session_state.get('current_index', 0)

        if action == 'next_question':
            if current >= total - 1:
                return {
                    'action': 'navigate',
                    'message': 'You are already on the last question.',
                    'data': {'target_index': current}
                }
            return {
                'action': 'navigate',
                'message': f'Moving to question {current + 2}.',
                'data': {'target_index': current + 1}
            }

        elif action == 'previous_question':
            if current <= 0:
                return {
                    'action': 'navigate',
                    'message': 'You are already on the first question.',
                    'data': {'target_index': current}
                }
            return {
                'action': 'navigate',
                'message': f'Going back to question {current}.',
                'data': {'target_index': current - 1}
            }

        elif action == 'goto_question':
            target = intent.get('target')
            if target and 1 <= target <= total:
                return {
                    'action': 'navigate',
                    'message': f'Going to question {target}.',
                    'data': {'target_index': target - 1}
                }
            else:
                return {
                    'action': 'error',
                    'message': f'Question number must be between 1 and {total}.',
                    'data': {}
                }

        elif action == 'repeat_question':
            return {
                'action': 'repeat',
                'message': 'Repeating the current question.',
                'data': {'target_index': current}
            }

        elif action == 'skip_question':
            return {
                'action': 'skip',
                'message': f'Skipping question {current + 1}.',
                'data': {'target_index': min(current + 1, total - 1), 'skipped_index': current}
            }

        elif action == 'first_question':
            return {
                'action': 'navigate',
                'message': 'Going to the first question.',
                'data': {'target_index': 0}
            }

        elif action == 'last_question':
            return {
                'action': 'navigate',
                'message': f'Going to the last question, question {total}.',
                'data': {'target_index': total - 1}
            }

        elif action == 'get_status':
            answered = session_state.get('answered_count', 0)
            skipped = session_state.get('skipped_count', 0)
            unanswered = total - answered - skipped
            time_remaining = session_state.get('time_remaining_seconds', 0)
            minutes = time_remaining // 60

            msg = (f"You have answered {answered} out of {total} questions. "
                   f"{skipped} are skipped. {unanswered} are unanswered. "
                   f"{minutes} minutes remaining.")
            return {
                'action': 'status',
                'message': msg,
                'data': {
                    'answered': answered,
                    'skipped': skipped,
                    'unanswered': unanswered,
                    'total': total,
                    'time_remaining': time_remaining
                }
            }

        return {'action': 'error', 'message': 'Unknown navigation command.', 'data': {}}

    def _handle_control(self, intent, session_state):
        """Handle control commands."""
        action = intent['action']

        if action == 'pause':
            return {'action': 'pause', 'message': 'Exam paused.', 'data': {}}
        elif action == 'resume':
            return {'action': 'resume', 'message': 'Exam resumed.', 'data': {}}
        elif action == 'speed_up':
            return {'action': 'speed_change', 'message': 'Reading speed increased.', 'data': {'change': 25}}
        elif action == 'slow_down':
            return {'action': 'speed_change', 'message': 'Reading speed decreased.', 'data': {'change': -25}}
        elif action == 'submit_exam':
            return {'action': 'submit', 'message': 'Submitting exam...', 'data': {}}
        elif action == 'read_answer':
            return {'action': 'read_answer', 'message': '', 'data': {}}

        return {'action': 'error', 'message': 'Unknown control command.', 'data': {}}

    def _handle_answer(self, intent, session_state, confidence, threshold):
        """Handle answer input with confidence confirmation."""
        answer_text = intent['original_text']

        if confidence < threshold:
            # Low confidence — ask for confirmation
            self.confirmation_pending = True
            self.pending_answer = answer_text
            return {
                'action': 'confirm_answer',
                'message': f'I heard: "{answer_text}". Say Confirm to save, or Repeat to try again.',
                'data': {'pending_answer': answer_text, 'confidence': confidence}
            }
        else:
            # High confidence — save directly
            return {
                'action': 'save_answer',
                'message': f'Answer saved: "{answer_text}".',
                'data': {'answer': answer_text, 'confidence': confidence}
            }

    def _handle_confirmation(self, intent):
        """Handle confirm/deny in confirmation flow."""
        if intent['action'] == 'confirm':
            answer = self.pending_answer
            self.confirmation_pending = False
            self.pending_answer = None
            return {
                'action': 'save_answer',
                'message': f'Answer confirmed and saved: "{answer}".',
                'data': {'answer': answer, 'confirmed': True}
            }
        else:
            self.confirmation_pending = False
            self.pending_answer = None
            return {
                'action': 'retry_answer',
                'message': 'Please say your answer again.',
                'data': {}
            }
