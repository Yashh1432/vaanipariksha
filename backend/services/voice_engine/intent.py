"""
Voice Intent Classifier — distinguishes navigation commands, control commands, and answer input.

Design principles:
  1. Commands are matched before answers — a false-positive command is worse than a missed one.
  2. 'goto' is matched BEFORE generic 'next'/'back' to prevent "question 5" being caught as 'next'.
  3. 'read_answer' is checked before other control commands (highest priority after navigation).
  4. Hindi phonetic aliases are included for accessibility in Indian exam contexts.
  5. Returns a 'match_confidence' key (0.0–1.0) reflecting how specific the match was.
"""
import re

# ---------------------------------------------------------------------------
# Navigation command patterns
# Order within each list matters: more-specific patterns come first.
# ---------------------------------------------------------------------------
NAVIGATION_COMMANDS = [
    # --- goto (must be checked BEFORE 'next' / 'back' to avoid "question 5" ambiguity) ---
    {
        'name': 'goto',
        'action': 'goto_question',
        'priority': 10,  # higher = checked first
        'patterns': [
            r'(?:go\s+to|jump\s+to|open)\s+question\s+(\d+)',
            r'question\s+number\s+(\d+)',
            r'question\s+(\d+)',           # "question 5"
            r'go\s+to\s+(\d+)',
            r'prashn\s+(\d+)',             # Hindi: "prashn panch"
        ],
    },
    # --- next ---
    {
        'name': 'next',
        'action': 'next_question',
        'priority': 5,
        'patterns': [
            r'\bnext\s+question\b',
            r'\bnext\b',
            r'\bforward\b',
            r'\bmove\s+on\b',
            r'\bagla\b',                   # Hindi: "agla" (next)
            r'\bagla\s+sawal\b',
        ],
    },
    # --- previous ---
    {
        'name': 'previous',
        'action': 'previous_question',
        'priority': 5,
        'patterns': [
            r'\bprevious\s+question\b',
            r'\bprev\s+question\b',
            r'\bprevious\b',
            r'\bprev\b',
            r'\bgo\s+back\b',
            r'\bback\b',
            r'\bpichla\b',                 # Hindi: "pichla" (previous)
            r'\bpichla\s+sawal\b',
        ],
    },
    # --- repeat ---
    {
        'name': 'repeat',
        'action': 'repeat_question',
        'priority': 5,
        'patterns': [
            r'\brepeat\s+question\b',
            r'\brepeat\b',
            r'\bsay\s+again\b',
            r'\bread\s+again\b',
            r'\bonce\s+more\b',
            r'\bagain\b',
            r'\bdubara\b',                 # Hindi: "dubara" (again)
            r'\bphir\s+se\b',              # Hindi: "phir se" (once more)
        ],
    },
    # --- skip  (kept narrow — "pass" removed to avoid "I will pass the exam" triggering it) ---
    {
        'name': 'skip',
        'action': 'skip_question',
        'priority': 5,
        'patterns': [
            r'\bskip\s+question\b',
            r'\bskip\b',
            r'\bleave\s+(?:it\s+)?blank\b',
            r'\bchodo\b',                  # Hindi: "chodo" (leave/skip)
            r'\baage\s+badh\b',            # Hindi: "aage badh" (move on / skip)
        ],
    },
    # --- status ---
    {
        'name': 'status',
        'action': 'get_status',
        'priority': 4,
        'patterns': [
            r'\bgive\s+me\s+(?:my\s+)?status\b',
            r'\bshow\s+(?:my\s+)?status\b',
            r'\bmy\s+progress\b',
            r'\bstatus\b',
            r'\bprogress\b',
            r'\bhow\s+many\s+(?:questions\s+)?(?:left|remaining)\b',
            r'\bbaaki\b',                  # Hindi: "baaki" (remaining)
        ],
    },
    # --- first question ---
    {
        'name': 'first',
        'action': 'first_question',
        'priority': 4,
        'patterns': [
            r'\b(?:go\s+to\s+)?first\s+question\b',
            r'\bgo\s+to\s+(?:the\s+)?start\b',
            r'\bbeginning\b',
            r'\bpehla\s+sawal\b',          # Hindi: "pehla sawal" (first question)
        ],
    },
    # --- last question ---
    {
        'name': 'last',
        'action': 'last_question',
        'priority': 4,
        'patterns': [
            r'\b(?:go\s+to\s+)?last\s+question\b',
            r'\bgo\s+to\s+(?:the\s+)?end\b',
            r'\baakhri\s+sawal\b',         # Hindi: "aakhri sawal" (last question)
        ],
    },
]

# ---------------------------------------------------------------------------
# Control command patterns
# read_answer placed FIRST so it isn't shadowed by generic "what" → answer
# ---------------------------------------------------------------------------
CONTROL_COMMANDS = [
    {
        'name': 'read_answer',
        'action': 'read_answer',
        'priority': 9,  # checked before pause/resume/speed
        'patterns': [
            r'\bread\s+(?:my\s+)?(?:current\s+)?answer\b',
            r'\bwhat(?:\s+is|\s+was)?\s+my\s+answer\b',
            r'\bshow\s+(?:my\s+)?answer\b',
            r'\bread\s+back\b',
            r'\bmy\s+answer\b',
            r'\bjo\s+meine\s+bola\b',     # Hindi: "jo meine bola" (what I said)
        ],
    },
    {
        'name': 'pause',
        'action': 'pause',
        'priority': 5,
        'patterns': [
            r'\bpause\b',
            r'\bhold\s+on\b',
            r'\bwait\b',
            r'\bruk\b',                    # Hindi: "ruk" (stop/wait)
        ],
    },
    {
        'name': 'resume',
        'action': 'resume',
        'priority': 5,
        'patterns': [
            r'\bresume\b',
            r'\bcontinue\b',
            r'\bgo\s+on\b',
            r'\bstart\s+again\b',
            r'\bchalu\b',                  # Hindi: "chalu" (start/continue)
        ],
    },
    {
        'name': 'speed_up',
        'action': 'speed_up',
        'priority': 4,
        'patterns': [
            r'\bspeed\s+up\b',
            r'\bfaster\b',
            r'\bincrease\s+speed\b',
            r'\btez\b',                    # Hindi: "tez" (fast)
        ],
    },
    {
        'name': 'slow_down',
        'action': 'slow_down',
        'priority': 4,
        'patterns': [
            r'\bslow\s+down\b',
            r'\bslower\b',
            r'\bdecrease\s+speed\b',
            r'\bdhire\b',                  # Hindi: "dhire" (slow)
        ],
    },
    {
        'name': 'submit',
        'action': 'submit_exam',
        # submit intentionally given lower priority so "submit" in an answer text is less likely
        # to trigger accidentally — the student must say the word in isolation or paired clearly.
        'priority': 3,
        'patterns': [
            r'\bsubmit\s+(?:the\s+)?exam\b',
            r'\bfinish\s+(?:the\s+)?exam\b',
            r'\bend\s+(?:the\s+)?exam\b',
            r'\bi(?:\s+am|\s*\'m)\s+done\b',
            r'\bsubmit\b',
            r'\bfinish\b',
            r'\bjama\s+karo\b',            # Hindi: "jama karo" (submit)
        ],
    },
]

# ---------------------------------------------------------------------------
# Confirmation patterns (used only during CONFIRMING_RESPONSE state)
# ---------------------------------------------------------------------------
CONFIRMATION_COMMANDS = [
    {
        'name': 'confirm',
        'action': 'confirm',
        'patterns': [
            r'\bconfirm\b',
            r'\byes\b',
            r'\byep\b',
            r'\byeah\b',
            r'\bha[a]?n\b',               # Hindi: "haan" (yes)
            r'\bcorrect\b',
            r'\bthat(?:\'s|\s+is)\s+right\b',
            r'\bright\b',
            r'\bok(?:ay)?\b',
            r'\bsave\b',
            r'\btheek\b',                  # Hindi: "theek" (okay/correct)
        ],
    },
    {
        'name': 'deny',
        'action': 'deny',
        'patterns': [
            r'\bno\b',
            r'\bnahi[n]?\b',              # Hindi: "nahin" (no)
            r'\bwrong\b',
            r'\btry\s+again\b',
            r'\bincorrect\b',
            r'\bnope\b',
            r'\bcancel\b',
            r'\bredo\b',
            r'\brepeat\b',
        ],
    },
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def classify_intent(text, context='normal'):
    """
    Classify the intent of a spoken text input.

    Args:
        text    : Raw recognised speech text (may be mixed case).
        context : 'normal' | 'confirming'

    Returns:
        dict:
            type            : 'navigation' | 'control' | 'confirmation' | 'answer' | 'empty'
            action          : specific action string
            target          : int | None  (question number for goto)
            original_text   : unchanged input
            match_confidence: float 0.0–1.0 indicating specificity of match
                              (1.0 = long/specific pattern matched, 0.5 = short keyword matched,
                               0.0 = treated as answer)
    """
    if not text or not text.strip():
        return _result('empty', 'none', None, text or '', 0.0)

    text_norm = text.lower().strip()

    # ── Confirmation context ──────────────────────────────────────────────
    if context == 'confirming':
        for cmd in CONFIRMATION_COMMANDS:
            for pat in cmd['patterns']:
                if re.search(pat, text_norm):
                    return _result('confirmation', cmd['action'], None, text, 1.0)
        # Unrecognised in confirm context → treat as deny (safer than saving bad answer)
        return _result('confirmation', 'deny', None, text, 0.3)

    # ── Navigation commands ───────────────────────────────────────────────
    # Sort by descending priority so high-priority entries (like goto) run first.
    for cmd in sorted(NAVIGATION_COMMANDS, key=lambda c: -c['priority']):
        for pat in cmd['patterns']:
            match = re.search(pat, text_norm)
            if match:
                target = None
                if cmd['name'] == 'goto' and match.lastindex and match.lastindex >= 1:
                    try:
                        target = int(match.group(1))
                    except (IndexError, ValueError):
                        target = None
                # Confidence: longer pattern strings → more specific → higher confidence
                conf = min(1.0, 0.5 + len(pat) / 120)
                return _result('navigation', cmd['action'], target, text, conf)

    # ── Control commands ─────────────────────────────────────────────────
    for cmd in sorted(CONTROL_COMMANDS, key=lambda c: -c['priority']):
        for pat in cmd['patterns']:
            if re.search(pat, text_norm):
                conf = min(1.0, 0.5 + len(pat) / 120)
                return _result('control', cmd['action'], None, text, conf)

    # ── Answer (fallback) ─────────────────────────────────────────────────
    return _result('answer', 'record_answer', None, text, 0.0)


def _result(type_, action, target, original_text, match_confidence):
    return {
        'type': type_,
        'action': action,
        'target': target,
        'original_text': original_text,
        'match_confidence': match_confidence,
    }
