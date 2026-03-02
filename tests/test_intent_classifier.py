import pytest

from backend.services.voice_engine.intent import classify_intent


@pytest.mark.parametrize(
    "text, expected_action",
    [
        ("next question", "next_question"),
        ("previous question", "previous_question"),
        ("go to question 5", "goto_question"),
        ("repeat the question", "repeat_question"),
        ("skip this one", "skip_question"),
        ("give me status", "get_status"),
        ("pause the exam", "pause"),
        ("resume now", "resume"),
        ("speed up", "speed_up"),
        ("slow down", "slow_down"),
        ("submit exam", "submit_exam"),
        ("read my answer", "read_answer"),
    ],
)
def test_navigation_and_control_commands(text, expected_action):
    result = classify_intent(text)
    assert result["type"] in {"navigation", "control"}
    assert result["action"] == expected_action


@pytest.mark.parametrize(
    "text, expected_type, expected_action",
    [
        ("yes, that's correct", "confirmation", "confirm"),
        ("no, repeat it", "confirmation", "deny"),
    ],
)
def test_confirmation_commands(text, expected_type, expected_action):
    result = classify_intent(text, context="confirming")
    assert result["type"] == expected_type
    assert result["action"] == expected_action


def test_falls_back_to_answer_when_no_command_matches():
    text = "The capital of India is New Delhi"
    result = classify_intent(text)
    assert result["type"] == "answer"
    assert result["action"] == "record_answer"
