/**
 * VaaniPariksha -- Exam Interface (Voice-Driven State Machine)
 *
 * States:
 *   WAITING_FOR_START   - System idle, waiting for spacebar
 *   READING_DESCRIPTION - System reads exam description aloud
 *   READING_QUESTION    - System reading current question aloud
 *   WAITING_FOR_RESPONSE- System listening for student answer or command
 *   CONFIRMING_RESPONSE - Low confidence: asking student to confirm or repeat
 *   NAVIGATING          - Processing navigation between questions
 *   PAUSED              - Exam paused by student
 *   COMPLETED           - Exam submitted
 *
 * 100% voice-driven for blind students.
 * Only keyboard input: SPACEBAR to begin.
 * All interaction after start is via voice.
 */
(function () {
    'use strict';

    // ===================== CONSTANTS =====================
    const urlParams = new URLSearchParams(window.location.search);
    const SESSION_ID = urlParams.get('session_id') || document.getElementById('examApp').dataset.sessionId;
    const CONFIDENCE_THRESHOLD = 0.7;
    const AUTO_SAVE_INTERVAL_MS = 30000;

    // ===================== STATE =====================
    const State = {
        WAITING_FOR_START: 'WAITING_FOR_START',
        READING_DESCRIPTION: 'READING_DESCRIPTION',
        READING_QUESTION: 'READING_QUESTION',
        WAITING_FOR_RESPONSE: 'WAITING_FOR_RESPONSE',
        CONFIRMING_RESPONSE: 'CONFIRMING_RESPONSE',
        NAVIGATING: 'NAVIGATING',
        PAUSED: 'PAUSED',
        COMPLETED: 'COMPLETED',
    };

    let currentState = State.WAITING_FOR_START;
    let questions = [];
    let currentIndex = 0;
    let totalQuestions = 0;
    let timeRemaining = 0;
    let totalTime = 0;
    let timerInterval = null;
    let autoSaveInterval = null;
    let pendingAnswer = '';
    let speechRate = 1.0;
    let answers = {};      // question_id -> answer_text
    let statuses = {};     // question_id -> 'answered' | 'skipped' | 'unanswered'
    let examTitle = '';
    let examDuration = 0;

    // ===================== DOM =====================
    const micBtn = document.getElementById('micBtn');
    const voiceStatus = document.getElementById('voiceStatus');
    const soundWaves = document.getElementById('soundWaves');
    const questionNumber = document.getElementById('questionNumber');
    const questionType = document.getElementById('questionType');
    const questionText = document.getElementById('questionText');
    const mcqOptions = document.getElementById('mcqOptions');
    const answerArea = document.getElementById('answerArea');
    const answerInput = document.getElementById('answerInput');
    const confirmPrompt = document.getElementById('confirmationPrompt');
    const confirmTextEl = document.getElementById('confirmText');
    const timerDisplay = document.getElementById('timerDisplay');
    const timerProgress = document.getElementById('timerProgress');
    const speedSlider = document.getElementById('speedSlider');
    const speedValue = document.getElementById('speedValue');
    const questionNavGrid = document.getElementById('questionNavGrid');

    // ===================== AUDIO RECORDING & API =====================
    const audioRecorder = new AudioRecorder();
    let isListening = false;

    audioRecorder.onStart = function() {
        isListening = true;
        micBtn.classList.add('active');
        soundWaves.style.display = 'flex';
        voiceStatus.textContent = 'Listening...';
        document.getElementById('voiceIndicator').classList.add('listening');
        document.getElementById('voiceIndicator').classList.remove('speaking');
    };

    audioRecorder.onStop = function() {
        stopListeningUI();
    };

    audioRecorder.onError = function(err) {
        stopListeningUI();
        speak('There was an error accessing your microphone.', function() {});
    };

    const synth = window.speechSynthesis;
    let ttsVoice = null;
    let currentUtterance = null;

    /**
     * Speak text aloud, then execute callback when done.
     * This is the PRIMARY output channel for the blind student.
     */
    function speak(text, callback) {
        if (!synth) { if (callback) callback(); return; }
        synth.cancel(); // Cancel any ongoing speech
        currentUtterance = null;

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = speechRate;
        // Prefer an Indian English or configured voice if available
        if (ttsVoice) {
            utterance.voice = ttsVoice;
            utterance.lang = ttsVoice.lang;
        } else {
            utterance.lang = 'en-IN';
        }

        voiceStatus.textContent = 'Speaking...';
        document.getElementById('voiceIndicator').classList.add('speaking');
        document.getElementById('voiceIndicator').classList.remove('listening');

        utterance.onend = function () {
            document.getElementById('voiceIndicator').classList.remove('speaking');
            currentUtterance = null;
            if (callback) callback();
        };

        utterance.onerror = function () {
            document.getElementById('voiceIndicator').classList.remove('speaking');
            currentUtterance = null;
            if (callback) callback();
        };

        currentUtterance = utterance;
        synth.speak(utterance);
    }

    function startListening() {
        if (isListening) return;
        audioRecorder.start();
    }

    function stopListeningUI() {
        isListening = false;
        micBtn.classList.remove('active');
        soundWaves.style.display = 'none';
        document.getElementById('voiceIndicator').classList.remove('listening');
    }

    async function stopListeningFull() {
        if (!isListening) return;
        
        voiceStatus.textContent = 'Processing Server response...';
        
        const audioBlob = await audioRecorder.stop();
        if (audioBlob && audioBlob.size > 100) {
            await processAudioWithBackend(audioBlob);
        } else {
            // Re-listen if too short
            relistenCurrentState();
        }
    }

    function interruptAndListen() {
        // Allow the student to "barge in" by interrupting TTS and immediately recording.
        if (synth && currentUtterance) {
            synth.cancel();
            currentUtterance = null;
        }
        if (!isListening) {
            startListening();
        }
    }

    async function processAudioWithBackend(audioBlob) {
        const formData = new FormData();
        formData.append('audio', audioBlob, 'record.wav');
        formData.append('session_id', SESSION_ID);

        try {
            const response = await fetch('/api/voice/process_audio', {
                method: 'POST',
                body: formData
            });
            const result = await response.json();
            
            // Expected backend format: { action: '...', message: '...', data: {...} }
            handleBackendCommand(result);
        } catch (err) {
            console.error('Audio processing failed:', err);
            speak('There was an error communicating with the server. Let us try again.', function() {
                relistenCurrentState();
            });
        }
    }

    // ===================== STATE MACHINE =====================

    function transition(newState) {
        console.log('[STATE] ' + currentState + ' -> ' + newState);
        currentState = newState;
        updateStateDisplay();
    }

    function updateStateDisplay() {
        var stateLabels = {};
        stateLabels[State.WAITING_FOR_START] = 'Press SPACEBAR to begin';
        stateLabels[State.READING_DESCRIPTION] = 'Reading exam description...';
        stateLabels[State.READING_QUESTION] = 'Reading question...';
        stateLabels[State.WAITING_FOR_RESPONSE] = 'Listening for your answer or command...';
        stateLabels[State.CONFIRMING_RESPONSE] = 'Please confirm your answer...';
        stateLabels[State.NAVIGATING] = 'Navigating...';
        stateLabels[State.PAUSED] = 'Exam paused. Say "resume" to continue.';
        stateLabels[State.COMPLETED] = 'Exam completed.';
        voiceStatus.textContent = stateLabels[currentState] || '';
    }

    // ---- State: WAITING_FOR_START ----
    function stateWaitingForStart() {
        transition(State.WAITING_FOR_START);
        speak('Welcome to VaaniPariksha. Press the space bar when you are ready to begin.');
    }

    // ---- State: READING_DESCRIPTION ----
    function stateReadDescription() {
        transition(State.READING_DESCRIPTION);

        var desc = 'You are about to begin the exam: ' + examTitle + '. ';
        desc += 'This exam has ' + totalQuestions + ' questions. ';
        desc += 'You have ' + examDuration + ' minutes to complete it. ';
        desc += 'The system will read each question aloud. ';
        desc += 'After each question, you can answer by speaking, or say commands like: ';
        desc += 'next question, previous question, skip, repeat, go to question number, or give me status. ';
        desc += 'Your answers will be saved automatically. ';
        desc += 'Let us begin. Starting the timer now.';

        speak(desc, function () {
            // Start timer and move to first question
            startTimer();
            startAutoSave();
            stateReadQuestion();
        });
    }

    // ---- State: READING_QUESTION ----
    function stateReadQuestion() {
        transition(State.READING_QUESTION);

        if (currentIndex < 0 || currentIndex >= questions.length) {
            currentIndex = 0;
        }

        var q = questions[currentIndex];
        displayQuestionOnScreen(q);
        updateNavGrid();
        updateProgress();
        updateNavOnServer(currentIndex);

        // Build speech text
        var speech = 'Question ' + q.question_number + '. ';

        // Type announcement
        var typeLabels = {
            'mcq': 'Multiple choice',
            'true_false': 'True or False',
            'fill_blank': 'Fill in the blank',
            'short_answer': 'Short answer',
            'long_answer': 'Long answer'
        };
        speech += (typeLabels[q.question_type] || 'Question') + '. ';

        // Marks
        if (q.marks) {
            speech += q.marks + ' marks. ';
        }

        // Question text
        speech += q.question_text + '. ';

        // MCQ options
        if (q.options && q.options.length > 0) {
            speech += 'The options are: ';
            q.options.forEach(function (opt) {
                speech += 'Option ' + opt.label + ': ' + opt.text + '. ';
            });
        }

        // Sub-questions
        if (q.sub_questions && q.sub_questions.length > 0) {
            speech += 'This question has ' + q.sub_questions.length + ' parts. ';
            q.sub_questions.forEach(function (sq) {
                speech += 'Part ' + (sq.sub_label || sq.label) + ': ' + (sq.question_text || sq.text) + '. ';
            });
        }

        // Check if already answered
        if (answers[q.id]) {
            speech += 'You have already answered this question with: ' + answers[q.id] + '. ';
        }

        speak(speech, function () {
            stateWaitingForResponse();
        });
    }

    // ---- State: WAITING_FOR_RESPONSE ----
    function stateWaitingForResponse() {
        transition(State.WAITING_FOR_RESPONSE);
        confirmPrompt.style.display = 'none';

        // Prompt the student
        speak('What would you like to do? You can say your answer, or say a command like next, skip, or give me status.', function () {
            // Start listening
            startListening();
        });
    }

    // ---- State: CONFIRMING_RESPONSE ----
    function stateConfirmResponse(answerText) {
        transition(State.CONFIRMING_RESPONSE);
        pendingAnswer = answerText;

        confirmPrompt.style.display = 'block';
        confirmTextEl.textContent = 'I heard: "' + answerText + '". Say Confirm to save or Repeat to try again.';

        speak('I heard: "' + answerText + '". Say Confirm to save this answer, or say Repeat to try again.', function () {
            startListening();
        });
    }

    // ---- State: NAVIGATING ----
    function stateNavigate(targetIndex, message) {
        transition(State.NAVIGATING);

        currentIndex = targetIndex;

        speak(message, function () {
            stateReadQuestion();
        });
    }

    // ---- State: COMPLETED ----
    function stateCompleted() {
        transition(State.COMPLETED);
        clearInterval(timerInterval);
        clearInterval(autoSaveInterval);

        speak('Your exam has been submitted. The answer PDF is being generated. Thank you for using VaaniPariksha.', function () {
            // Show download UI
            showCompletionScreen();
        });
    }

    // ===================== VOICE COMMAND HANDLER (FROM BACKEND) =====================

    function handleBackendCommand(result) {
        console.log('[BACKEND CMD]', result);
        
        const action = result.action;
        const msg = result.message || '';
        const data = result.data || {};

        if (action === 'error') {
            speak(msg, function() { relistenCurrentState(); });
        } else if (action === 'navigate') {
            stateNavigate(data.target_index, msg);
        } else if (action === 'skip') {
            skipCurrentQuestion();
            stateNavigate(data.target_index, msg);
        } else if (action === 'repeat') {
            speak(msg, function() { stateReadQuestion(); });
        } else if (action === 'status') {
            speak(msg, function() { relistenCurrentState(); });
        } else if (action === 'pause') {
            pauseExam();
        } else if (action === 'resume') {
            resumeExam();
        } else if (action === 'speed_change') {
            adjustSpeed(data.change > 0 ? 0.25 : -0.25);
            speak(msg, function() { relistenCurrentState(); });
        } else if (action === 'submit') {
            confirmSubmit();
        } else if (action === 'read_answer') {
            readCurrentAnswer();
        } else if (action === 'confirm_answer') {
            stateConfirmResponse(data.pending_answer);
        } else if (action === 'save_answer') {
            if (currentState === State.WAITING_FOR_RESPONSE || currentState === State.CONFIRMING_RESPONSE) {
                // High confidence or newly confirmed
                saveCurrentAnswer(data.answer, data.confidence || 1.0);
                confirmPrompt.style.display = 'none';
                speak(msg + ' What would you like to do next?', function() {
                    transition(State.WAITING_FOR_RESPONSE);
                    startListening();
                });
            } else if (currentState === State.CONFIRMING_RESPONSE && pendingAnswer === '__SUBMIT__') {
                if (data.confirmed || /\b(yes|confirm|submit|ok|okay)\b/.test(data.answer.toLowerCase())) {
                    pendingAnswer = '';
                    submitExam();
                } else {
                    pendingAnswer = '';
                    speak('Submission cancelled. Returning to your exam.', function () {
                        transition(State.WAITING_FOR_RESPONSE);
                        startListening();
                    });
                }
            }
        } else if (action === 'retry_answer') {
            confirmPrompt.style.display = 'none';
            speak(msg, function() {
                transition(State.WAITING_FOR_RESPONSE);
                startListening();
            });
        }
    }

    function relistenCurrentState() {
        if (currentState === State.WAITING_FOR_RESPONSE ||
            currentState === State.CONFIRMING_RESPONSE ||
            currentState === State.PAUSED) {
            setTimeout(function () { startListening(); }, 500);
        }
    }

    // ===================== EXAM ACTIONS =====================

    function announceStatus() {
        var answered = 0, skipped = 0, unanswered = 0;
        questions.forEach(function (q) {
            var s = statuses[q.id] || 'unanswered';
            if (s === 'answered') answered++;
            else if (s === 'skipped') skipped++;
            else unanswered++;
        });

        var minutes = Math.floor(timeRemaining / 60);
        var msg = 'You have answered ' + answered + ' out of ' + totalQuestions + ' questions. ';
        msg += skipped + ' are skipped. ';
        msg += unanswered + ' are unanswered. ';
        msg += minutes + ' minutes remaining.';

        speak(msg, function () {
            startListening();
        });
    }

    function readCurrentAnswer() {
        var q = questions[currentIndex];
        var answer = answers[q.id];
        if (answer) {
            speak('Your current answer for question ' + q.question_number + ' is: ' + answer + '. What would you like to do?', function () {
                startListening();
            });
        } else {
            speak('You have not answered question ' + q.question_number + ' yet. What would you like to do?', function () {
                startListening();
            });
        }
    }

    function pauseExam() {
        transition(State.PAUSED);
        clearInterval(timerInterval);
        speak('Exam paused. Say resume when you are ready to continue.', function () {
            startListening();
        });
    }

    function resumeExam() {
        startTimer();
        speak('Exam resumed.', function () {
            stateReadQuestion();
        });
    }

    function confirmSubmit() {
        stopListeningFull();
        
        var answered = 0, unanswered = 0;
        questions.forEach(function (q) {
            if (statuses[q.id] === 'answered') answered++;
            else unanswered++;
        });
        
        var msg = 'You have answered ' + answered + ' out of ' + totalQuestions + ' questions. ';
        msg += unanswered + ' are unanswered. ';
        msg += 'Are you sure you want to submit? Say yes to submit, or no to continue.';
        
        speak(msg, function () {
            transition(State.CONFIRMING_RESPONSE);
            pendingAnswer = '__SUBMIT__';
            startListening();
        });
    }

    // Base confirmation handler for normal answer confirmation
    function handleConfirmationInput(text) {
        var normalized = (text || '').toLowerCase().trim();

        // If there is no pending answer (or we're in submit flow), just return to listening
        if (!pendingAnswer || pendingAnswer === '__SUBMIT__') {
            transition(State.WAITING_FOR_RESPONSE);
            startListening();
            return;
        }

        if (/\b(yes|confirm|ok|okay|save)\b/.test(normalized)) {
            // Save the pending answer with high confidence
            saveCurrentAnswer(pendingAnswer, 1.0);
            pendingAnswer = '';
            confirmPrompt.style.display = 'none';
            speak('Answer saved. What would you like to do next?', function () {
                transition(State.WAITING_FOR_RESPONSE);
                startListening();
            });
        } else if (/\b(no|repeat|change|again)\b/.test(normalized)) {
            // Discard and repeat the question
            pendingAnswer = '';
            confirmPrompt.style.display = 'none';
            speak('Okay, let me repeat the question.', function () {
                stateReadQuestion();
            });
        } else {
            // Unclear response — ask again
            speak('Please say confirm to save your answer, or repeat to try again.', function () {
                startListening();
            });
        }
    }

    // Override confirmation for submit
    var originalConfirmHandler = handleConfirmationInput;
    handleConfirmationInput = function (text) {
        if (pendingAnswer === '__SUBMIT__') {
            var textLower = (text || '').toLowerCase().trim();
            if (/\b(yes|confirm|submit|ok|okay)\b/.test(textLower)) {
                pendingAnswer = '';
                submitExam();
            } else {
                pendingAnswer = '';
                speak('Submission cancelled. Returning to your exam.', function () {
                    transition(State.WAITING_FOR_RESPONSE);
                    startListening();
                });
            }
        } else {
            originalConfirmHandler(text);
        }
    };
    
    // ===================== ANSWER MANAGEMENT =====================

    function saveCurrentAnswer(text, confidence) {
        var q = questions[currentIndex];
        if (!q) return;

        answers[q.id] = text;
        statuses[q.id] = 'answered';

        if (q.question_type !== 'mcq') {
            answerInput.value = text;
        }

        saveAnswerToServer(q.id, text, confidence);
        updateProgress();
        updateNavGrid();
    }

    function skipCurrentQuestion() {
        var q = questions[currentIndex];
        if (!q) return;
        statuses[q.id] = 'skipped';

        fetch('/api/exam/' + SESSION_ID + '/skip', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question_id: q.id }),
        }).catch(function () {});

        updateProgress();
        updateNavGrid();
    }

    function saveAnswerToServer(questionId, text, confidence) {
        fetch('/api/exam/' + SESSION_ID + '/answer', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question_id: questionId,
                answer_text: text,
                confidence: confidence || 1.0
            }),
        }).catch(function () {});
    }

    function updateNavOnServer(index) {
        fetch('/api/exam/' + SESSION_ID + '/navigate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ index: index, time_remaining: timeRemaining }),
        }).catch(function () {});
    }

    // ===================== TIMER =====================

    function startTimer() {
        updateTimerDisplay();
        timerInterval = setInterval(function () {
            if (timeRemaining > 0) {
                timeRemaining--;
                updateTimerDisplay();
                checkTimeAlerts();
            } else {
                clearInterval(timerInterval);
                autoSubmitOnTimeout();
            }
        }, 1000);
    }

    function updateTimerDisplay() {
        var minutes = Math.floor(timeRemaining / 60);
        var seconds = timeRemaining % 60;
        timerDisplay.textContent = minutes + ':' + (seconds < 10 ? '0' : '') + seconds;

        var fraction = timeRemaining / totalTime;
        timerProgress.style.width = (fraction * 100) + '%';

        timerDisplay.className = 'timer-display';
        if (fraction < 0.05) timerDisplay.classList.add('danger');
        else if (fraction < 0.1) timerDisplay.classList.add('warning');
    }

    function checkTimeAlerts() {
        var elapsed = 1 - (timeRemaining / totalTime);
        var thresholds = [
            { pct: 0.75, spoken: false },
            { pct: 0.90, spoken: false },
            { pct: 0.95, spoken: false }
        ];

        // Store spoken state on window to avoid repeats
        if (!window._alertsSpoken) window._alertsSpoken = {};

        thresholds.forEach(function (t) {
            var alertSeconds = Math.round(totalTime * (1 - t.pct));
            if (timeRemaining === alertSeconds && !window._alertsSpoken[t.pct]) {
                window._alertsSpoken[t.pct] = true;
                var minLeft = Math.floor(timeRemaining / 60);
                var pctUsed = Math.round(t.pct * 100);
                // Interrupt and announce
                stopListeningFull();
                speak('Time alert: ' + pctUsed + ' percent of exam time used. ' + minLeft + ' minutes remaining.', function () {
                    if (currentState === State.WAITING_FOR_RESPONSE ||
                        currentState === State.CONFIRMING_RESPONSE) {
                        startListening();
                    }
                });
                showToast('Time alert: ' + pctUsed + '% used', 'warning');
            }
        });
    }

    function autoSubmitOnTimeout() {
        stopListeningFull();
        speak('Time is up. Your exam is being submitted automatically.', function () {
            submitExam();
        });
    }

    // ===================== AUTO-SAVE =====================

    function startAutoSave() {
        autoSaveInterval = setInterval(function () {
            fetch('/api/exam/' + SESSION_ID + '/autosave', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ time_remaining: timeRemaining }),
            }).catch(function () {});
        }, AUTO_SAVE_INTERVAL_MS);
    }

    // ===================== SUBMIT =====================

    function submitExam() {
        stopListeningFull();
        transition(State.COMPLETED);

        speak('Submitting your exam. Please wait.', function () {
            fetch('/api/exam/' + SESSION_ID + '/submit', { method: 'POST' })
                .then(function (res) { return res.json(); })
                .then(function (data) {
                    if (data.success) {
                        clearInterval(timerInterval);
                        clearInterval(autoSaveInterval);
                        speak('Your exam has been submitted successfully. The answer PDF has been generated. You can download it now. Thank you for using VaaniPariksha.', function () {
                            showCompletionScreen(data.pdf_url);
                        });
                    } else {
                        speak('There was an error submitting your exam. ' + (data.error || ''), function () {});
                    }
                })
                .catch(function () {
                    speak('There was a network error. Your answers have been auto-saved.', function () {});
                });
        });
    }

    function showCompletionScreen(pdfUrl) {
        document.getElementById('examApp').innerHTML =
            '<div style="text-align:center; padding:80px 20px;">' +
            '<h2 style="font-size:2rem; margin-bottom:16px; color: var(--accent-secondary);">Exam Submitted Successfully</h2>' +
            '<p style="color:var(--text-secondary); margin-bottom:32px;">Your answer-filled PDF has been generated.</p>' +
            (pdfUrl ? '<a href="' + pdfUrl + '" class="btn btn-primary btn-lg">Download Answer PDF</a><br><br>' : '') +
            '<a href="/dashboard" class="btn btn-secondary" style="margin-top:16px;">Go to Dashboard</a>' +
            '</div>';
    }

    // ===================== DISPLAY =====================

    function displayQuestionOnScreen(q) {
        questionNumber.textContent = 'Q' + q.question_number;
        questionType.textContent = (q.question_type || '').replace('_', ' ').replace(/\b\w/g, function (c) { return c.toUpperCase(); });
        questionText.textContent = q.question_text;

        if (q.question_type === 'mcq' && q.options && q.options.length > 0) {
            mcqOptions.style.display = 'flex';
            answerArea.style.display = 'none';
            renderMCQOptions(q);
        } else {
            mcqOptions.style.display = 'none';
            answerArea.style.display = 'block';
            answerInput.value = answers[q.id] || '';
        }

        document.getElementById('submitBtn').style.display =
            (currentIndex === questions.length - 1) ? 'inline-flex' : 'none';

        document.getElementById('prevBtn').disabled = (currentIndex === 0);
    }

    function renderMCQOptions(q) {
        mcqOptions.innerHTML = '';
        var currentAnswer = answers[q.id] || '';

        q.options.forEach(function (opt) {
            var div = document.createElement('div');
            div.className = 'mcq-option' + (currentAnswer === opt.label ? ' selected' : '');
            div.innerHTML = '<span class="option-label">' + opt.label + '</span><span>' + opt.text + '</span>';
            mcqOptions.appendChild(div);
        });
    }

    // ===================== PROGRESS & NAV GRID =====================

    function updateProgress() {
        var answered = 0, skipped = 0, unanswered = 0;
        questions.forEach(function (q) {
            var s = statuses[q.id] || 'unanswered';
            if (s === 'answered') answered++;
            else if (s === 'skipped') skipped++;
            else unanswered++;
        });
        document.getElementById('answeredCount').textContent = answered;
        document.getElementById('skippedCount').textContent = skipped;
        document.getElementById('unansweredCount').textContent = unanswered;
        document.getElementById('totalCount').textContent = totalQuestions;
    }

    function renderQuestionNav() {
        questionNavGrid.innerHTML = '';
        questions.forEach(function (q, i) {
            var btn = document.createElement('button');
            btn.className = 'q-nav-btn';
            btn.textContent = q.question_number;
            btn.title = 'Question ' + q.question_number;
            btn.setAttribute('aria-label', 'Go to question ' + q.question_number);
            btn.addEventListener('click', function () {
                stopListeningFull();
                stateNavigate(i, 'Going to question ' + q.question_number + '.');
            });
            questionNavGrid.appendChild(btn);
        });
    }

    function updateNavGrid() {
        var btns = questionNavGrid.querySelectorAll('.q-nav-btn');
        btns.forEach(function (btn, i) {
            btn.className = 'q-nav-btn';
            if (i === currentIndex) btn.classList.add('current');
            else {
                var s = statuses[questions[i] ? questions[i].id : ''] || 'unanswered';
                if (s === 'answered') btn.classList.add('answered');
                else if (s === 'skipped') btn.classList.add('skipped');
            }
        });
    }

    function adjustSpeed(delta) {
        speechRate = Math.max(0.5, Math.min(2, speechRate + delta));
        speedSlider.value = speechRate;
        speedValue.textContent = speechRate + 'x';
    }

    // ===================== LOCKDOWN =====================

    function setupLockdown() {
        document.getElementById('lockdownBanner').classList.add('visible');

        document.addEventListener('copy', function (e) { e.preventDefault(); });
        document.addEventListener('paste', function (e) { e.preventDefault(); });
        document.addEventListener('cut', function (e) { e.preventDefault(); });
        document.addEventListener('contextmenu', function (e) { e.preventDefault(); });

        document.addEventListener('visibilitychange', function () {
            if (document.hidden) {
                showToast('Tab switch detected! Stay on the exam page.', 'error');
            }
        });

        window.addEventListener('beforeunload', function (e) {
            if (currentState !== State.COMPLETED) {
                e.preventDefault();
                e.returnValue = 'Your exam is in progress. Are you sure you want to leave?';
            }
        });

        // Block dev tools (basic)
        document.addEventListener('keydown', function (e) {
            if (e.key === 'F12') { e.preventDefault(); }
            if (e.ctrlKey && e.shiftKey && (e.key === 'I' || e.key === 'J')) { e.preventDefault(); }
            if (e.ctrlKey && e.key === 'u') { e.preventDefault(); }
        });
    }

    // ===================== INITIALIZATION =====================

    function init() {
        setupLockdown();

        // SPACE key to start or interrupt reading
        document.addEventListener('keydown', function (e) {
            if (e.code === 'Space') {
                e.preventDefault();
                if (currentState === State.WAITING_FOR_START) {
                    startExamFlow();
                } else if (
                    currentState === State.READING_DESCRIPTION ||
                    currentState === State.READING_QUESTION ||
                    currentState === State.WAITING_FOR_RESPONSE ||
                    currentState === State.CONFIRMING_RESPONSE
                ) {
                    // Interrupt current speech and start listening immediately
                    interruptAndListen();
                }
            }
        });

        // Speed slider
        speedSlider.addEventListener('input', function () {
            speechRate = parseFloat(speedSlider.value);
            speedValue.textContent = speechRate + 'x';
        });

        // Manual nav buttons (for sighted assistants, not primary UX)
        document.getElementById('prevBtn').addEventListener('click', function () {
            if (currentIndex > 0) { stopListeningFull(); stateNavigate(currentIndex - 1, 'Previous question.'); }
        });
        document.getElementById('nextBtn').addEventListener('click', function () {
            if (currentIndex < questions.length - 1) { stopListeningFull(); stateNavigate(currentIndex + 1, 'Next question.'); }
        });
        document.getElementById('skipBtn').addEventListener('click', function () {
            stopListeningFull();
            skipCurrentQuestion();
            if (currentIndex < questions.length - 1) stateNavigate(currentIndex + 1, 'Question skipped.');
        });
        document.getElementById('submitBtn').addEventListener('click', function () {
            stopListeningFull();
            confirmSubmit();
        });

        // Confirmation buttons (backup for sighted)
        document.getElementById('confirmYes').addEventListener('click', function () {
            handleConfirmationInput('confirm');
        });
        document.getElementById('confirmNo').addEventListener('click', function () {
            handleConfirmationInput('repeat');
        });

        // Submit modal buttons (defensive in case modal wrapper is absent)
        document.getElementById('submitConfirm').addEventListener('click', function () {
            var submitModal = document.getElementById('submitModal');
            if (submitModal) {
                submitModal.classList.remove('active');
            }
            submitExam();
        });
        document.getElementById('submitCancel').addEventListener('click', function () {
            var submitModal = document.getElementById('submitModal');
            if (submitModal) {
                submitModal.classList.remove('active');
            }
        });

        // Initialize preferred TTS voice (try to pick an Indian English voice if available)
        if (synth) {
            const chooseVoice = () => {
                const voices = synth.getVoices() || [];
                ttsVoice =
                    voices.find(v => v.lang && v.lang.toLowerCase().startsWith('en-in')) ||
                    voices.find(v => v.lang && v.lang.toLowerCase().startsWith('en-gb')) ||
                    voices.find(v => v.lang && v.lang.toLowerCase().startsWith('en-us')) ||
                    null;
            };
            chooseVoice();
            if (typeof synth.onvoiceschanged !== 'undefined') {
                synth.onvoiceschanged = chooseVoice;
            }
        }

        // Load questions then announce
        loadQuestions().then(function () {
            renderQuestionNav();
            stateWaitingForStart();
        });
    }

    function startExamFlow() {
        // System asks: do you want to start?
        speak('Do you want to start the exam? Say yes to begin.', function () {
            // Because we removed the local `handleVoiceInput` in favor of backend processing,
            // we will temporarily set the state to something the backend command processor
            // can handle (like WAITING_FOR_RESPONSE) so it parses "yes" correctly,
            // or we just skip the voice confirmation if Spacebar is pressed, 
            // per the design "spacebar to begin".
            
            // For a robust offline setup, let's just start it immediately
            // when they press spacebar as per "Press SPACEBAR to begin" prompt.
            stateReadDescription();
        });
    }

    function loadQuestions() {
        return fetch('/api/exam/' + SESSION_ID + '/questions')
            .then(function (res) { return res.json(); })
            .then(function (data) {
                questions = data.questions;
                totalQuestions = data.total;
                currentIndex = data.current_index || 0;

                questions.forEach(function (q) {
                    statuses[q.id] = q.answer_status || 'unanswered';
                });

                return fetch('/api/exam/' + SESSION_ID + '/progress');
            })
            .then(function (res) { return res.json(); })
            .then(function (progress) {
                timeRemaining = progress.time_remaining_seconds || 3600;
                totalTime = timeRemaining;

                // Get exam info
                return fetch('/api/exams');
            })
            .then(function (res) { return res.json(); })
            .then(function (data) {
                // Find this exam
                if (data.exams && data.exams.length > 0) {
                    var exam = data.exams[0]; // Most recent
                    examTitle = exam.title || 'Examination';
                    examDuration = exam.duration_minutes || 60;
                }
            })
            .catch(function (err) {
                console.error('Failed to load questions', err);
            });
    }

    // ---- GO ----
    init();
})();
