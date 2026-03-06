/**
 * student_home.js — Voice-driven enrollment pipeline.
 *
 * Flow:
 *   Step 1: TTS "Please say your full name" → STT capture → confirm → name saved
 *   Step 2: TTS "Please say your enrollment number" → STT capture → confirm → enrollment saved
 *   Step 3: TTS "Thank you <name>. Starting your exam." → POST /api/exam/start → redirect
 *
 * If an exam_id is pre-loaded via ?exam=ID (examiner shared URL), the exam
 * starts immediately after enrollment. Otherwise the student would need an exam
 * ID — in this case the examiner MUST share the URL with the exam_id param.
 */

'use strict';

// ── State ──────────────────────────────────────────────────────────────────
const EnrollState = {
    IDLE: 'IDLE',
    LISTENING_NAME: 'LISTENING_NAME',
    CONFIRMING_NAME: 'CONFIRMING_NAME',
    LISTENING_ENROLLMENT: 'LISTENING_ENROLLMENT',
    CONFIRMING_ENROLLMENT: 'CONFIRMING_ENROLLMENT',
    STARTING: 'STARTING',
};

let state = EnrollState.IDLE;
let studentName = '';
let enrollment = '';
let confirming = false;   // are we in a confirm/deny loop?
const recorder = new AudioRecorder();

// ── DOM refs ───────────────────────────────────────────────────────────────
const voiceStatus   = document.getElementById('voiceStatus');
const promptText    = document.getElementById('promptText');
const micBtn        = document.getElementById('micBtn');
const soundWaves    = document.getElementById('soundWaves');
const heardBox      = document.getElementById('heardBox');
const heardText     = document.getElementById('heardText');
const confirmButtons= document.getElementById('confirmButtons');
const confirmYesBtn = document.getElementById('confirmYesBtn');
const confirmNoBtn  = document.getElementById('confirmNoBtn');
const enrolledSummary = document.getElementById('enrolledSummary');
const summaryName   = document.getElementById('summaryName');
const summaryEnroll = document.getElementById('summaryEnroll');
const startExamBtn  = document.getElementById('startExamBtn');
const examIdInput   = document.getElementById('examIdInput');
const dot1 = document.getElementById('dot1');
const dot2 = document.getElementById('dot2');
const dot3 = document.getElementById('dot3');

// ── TTS helper ────────────────────────────────────────────────────────────
function speak(text, onDone) {
    return new Promise(resolve => {
        window.speechSynthesis.cancel();
        const utt = new SpeechSynthesisUtterance(text);
        utt.rate  = 0.95;
        utt.pitch = 1.0;
        utt.onend = () => { if (onDone) onDone(); resolve(); };
        utt.onerror = () => resolve();
        promptText.textContent = text;
        window.speechSynthesis.speak(utt);
    });
}

// ── Mic animation ─────────────────────────────────────────────────────────
function setListening(active) {
    micBtn.style.background = active
        ? 'linear-gradient(135deg,#e74c3c,#c0392b)'
        : '';
    soundWaves.style.display = active ? 'flex' : 'none';
    voiceStatus.textContent  = active ? 'Listening…' : 'Processing…';
}

// ── Step dot helpers ──────────────────────────────────────────────────────
function markDot(dotEl, done = false) {
    dotEl.classList.toggle('active', !done);
    dotEl.classList.toggle('done',    done);
}

// ── Start the pipeline ────────────────────────────────────────────────────
async function startEnrollment() {
    if (state !== EnrollState.IDLE) return;
    voiceStatus.textContent = 'Welcome! Getting ready…';
    await speak('Welcome to VaaniPariksha. Let us get started.');
    await askForName();
}

async function askForName() {
    state = EnrollState.LISTENING_NAME;
    markDot(dot1);
    await speak('Please say your full name after the beep.');
    await recordAndProcess(handleNameResult);
}

async function handleNameResult(transcript) {
    if (!transcript || transcript.trim().length < 2) {
        await speak("Sorry, I didn't catch that. Please say your full name.");
        await recordAndProcess(handleNameResult);
        return;
    }
    heardBox.style.display = '';
    heardText.textContent = transcript;
    state = EnrollState.CONFIRMING_NAME;
    await speak(`I heard: ${transcript}. Say Yes to confirm or No to repeat.`);
    showConfirmButtons(
        async () => { // yes
            studentName = transcript.trim();
            hideConfirmButtons();
            markDot(dot1, true);
            await askForEnrollment();
        },
        async () => { // no
            hideConfirmButtons();
            await askForName();
        }
    );
}

async function askForEnrollment() {
    state = EnrollState.LISTENING_ENROLLMENT;
    markDot(dot2);
    heardBox.style.display = 'none';
    await speak('Please say your enrollment number.');
    await recordAndProcess(handleEnrollmentResult);
}

async function handleEnrollmentResult(transcript) {
    if (!transcript || transcript.trim().length < 1) {
        await speak("Sorry, I didn't hear that. Please say your enrollment number.");
        await recordAndProcess(handleEnrollmentResult);
        return;
    }
    // Normalise: keep alphanumeric only
    const cleaned = transcript.replace(/[^a-zA-Z0-9]/g, '').toUpperCase() || transcript;
    heardBox.style.display = '';
    heardText.textContent = cleaned;
    state = EnrollState.CONFIRMING_ENROLLMENT;
    await speak(`I heard enrollment: ${cleaned}. Say Yes to confirm or No to repeat.`);
    showConfirmButtons(
        async () => {
            enrollment = cleaned;
            hideConfirmButtons();
            markDot(dot2, true);
            markDot(dot3, true);
            await beginExam();
        },
        async () => {
            hideConfirmButtons();
            await askForEnrollment();
        }
    );
}

async function beginExam() {
    state = EnrollState.STARTING;
    heardBox.style.display = 'none';
    enrolledSummary.style.display = '';
    summaryName.textContent    = studentName;
    summaryEnroll.textContent  = enrollment;
    startExamBtn.style.display = '';

    const urlParams = new URLSearchParams(window.location.search);
    const examId = urlParams.get('exam') || '';
    if (!examId) {
        await speak(`Thank you ${studentName}. No exam is currently assigned. Please wait for the examiner to share your exam link.`);
        voiceStatus.textContent = 'Waiting for examiner to assign an exam.';
        return;
    }

    await speak(`Thank you ${studentName}. Starting your exam now.`);
    voiceStatus.textContent = 'Starting exam…';

    try {
        const res = await fetch('/api/exam/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                exam_id: examId,
                student_name: studentName,
                student_id: enrollment,
            }),
        });
        const data = await res.json();
        if (data.session_id) {
            window.location.href = `/exam/${data.session_id}`;
        } else {
            await speak('There was a problem starting the exam. Please ask the examiner for help.');
            voiceStatus.textContent = data.error || 'Error starting exam.';
        }
    } catch (err) {
        await speak('Network error. Please check your connection.');
        voiceStatus.textContent = 'Network error.';
    }
}

// ── Confirm buttons ───────────────────────────────────────────────────────
function showConfirmButtons(onYes, onNo) {
    confirmButtons.style.display = 'flex';
    // One-time listeners
    const yesHandler = async () => {
        cleanupBtn(confirmYesBtn, yesHandler);
        cleanupBtn(confirmNoBtn,  noHandler);
        confirmButtons.style.display = 'none';
        await onYes();
    };
    const noHandler  = async () => {
        cleanupBtn(confirmYesBtn, yesHandler);
        cleanupBtn(confirmNoBtn,  noHandler);
        confirmButtons.style.display = 'none';
        await onNo();
    };
    confirmYesBtn.addEventListener('click', yesHandler, { once: true });
    confirmNoBtn .addEventListener('click', noHandler,  { once: true });
}

function hideConfirmButtons() {
    confirmButtons.style.display = 'none';
}

function cleanupBtn(btn, handler) {
    btn.removeEventListener('click', handler);
}

// ── Audio recording + STT (via backend Vosk) ────────────────────────────
async function recordAndProcess(callback) {
    setListening(true);
    const blob = await recorder.recordSeconds(5);   // 5-second capture
    setListening(false);
    voiceStatus.textContent = 'Processing speech…';

    const formData = new FormData();
    formData.append('audio', blob, 'enrollment.wav');

    try {
        const res  = await fetch('/api/voice/transcribe', { method: 'POST', body: formData });
        const data = await res.json();
        const text = data.transcript || data.text || '';
        await callback(text);
    } catch {
        voiceStatus.textContent = 'Could not reach speech server.';
    }
}

// ── Spacebar kicks off everything ─────────────────────────────────────────
document.addEventListener('keydown', (e) => {
    if (e.code === 'Space' && state === EnrollState.IDLE) {
        e.preventDefault();
        startEnrollment();
    }
});

// Visual start button (for mouse/touch users)
startExamBtn.addEventListener('click', () => {
    if (state === EnrollState.IDLE) startEnrollment();
});
