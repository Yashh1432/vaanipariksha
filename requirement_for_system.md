# Requirements Document

## Introduction

VaaniPariksha is an AI-powered voice-based examination platform designed to enable visually impaired students to take examinations independently without requiring scribes or manual assistance. The system allows examiners to upload PDF-based question papers, which are intelligently parsed and converted into an interactive, voice-driven examination experience. Students can navigate, listen to questions, and provide answers entirely through voice commands, ensuring privacy, autonomy, and accessibility.

The platform is designed with inclusion, exam integrity, and real-world feasibility as core principles, aligning with public impact and accessible education goals.

---

## Glossary

- **VaaniPariksha**: The AI-powered voice-based examination platform  
- **Examiner**: Educational institution staff or examination board member who uploads question papers  
- **Student**: Visually impaired student taking the examination  
- **Question_Parser**: AI component that analyzes and structures PDF question papers  
- **Voice_Interface**: Speech-to-text and text-to-speech system for student interaction  
- **Answer_Generator**: Component that creates the final answer-filled PDF  
- **Session_Manager**: Component that tracks exam progress and state  
- **Audio_Engine**: Text-to-speech system that reads questions and instructions  
- **Speech_Recognizer**: Speech-to-text system that captures student responses  

---

## Non-Goals

The following are explicitly outside the scope of VaaniPariksha:

- The system does not evaluate, grade, or score student answers  
- The system does not provide hints, suggestions, or correctness feedback  
- The system does not replace institutional examination rules or policies  
- The system does not allow access to external internet resources during exams  
- The system does not perform automated proctoring or surveillance  

---

## Assumptions

- Examination papers follow a reasonably structured and readable format  
- Students have access to a microphone-enabled device  
- Educational institutions permit voice-based examination interfaces  
- A locally hosted backend and database are acceptable for demonstration during the hackathon  

---

## Hackathon Scope

For the AI for Bharat hackathon, VaaniPariksha will be implemented as a proof-of-concept (PoC) demonstrating an end-to-end voice-based examination experience for visually impaired students using a sample PDF question paper.

The hackathon implementation focuses on:
- Core voice-based interaction  
- PDF parsing for common exam formats  
- Independent exam attempt without scribes  
- Voice-based answer capture and answer-filled PDF generation  

Advanced scalability, multilingual support, and institutional integrations are considered post-hackathon enhancements.

---

## Requirements

### Requirement 1: PDF Question Paper Upload

**User Story:**  
As an examiner, I want to upload PDF-based question papers, so that visually impaired students can access the exam content through voice interaction.

#### Acceptance Criteria

1. WHEN an examiner uploads a PDF file, THE VaaniPariksha SHALL validate the file format and size constraints  
2. WHEN a valid PDF is uploaded, THE VaaniPariksha SHALL store the document securely and generate a unique exam identifier  
3. WHEN PDF upload fails, THE VaaniPariksha SHALL provide clear error messages indicating the specific issue  
4. THE VaaniPariksha SHALL support PDF files up to 50MB in size  
5. WHEN a PDF is successfully uploaded, THE VaaniPariksha SHALL initiate automatic parsing within 30 seconds  

---

### Requirement 2: Intelligent Question Paper Parsing

**User Story:**  
As an examiner, I want the system to automatically parse and structure uploaded question papers, so that students can navigate through different question types seamlessly.

#### Acceptance Criteria

1. WHEN a PDF is processed, THE Question_Parser SHALL extract all text content while preserving question structure  
2. THE Question_Parser SHALL automatically detect question types including:
   - Multiple Choice Questions (MCQs)  
   - Fill in the Blanks  
   - True/False  
   - Short Answer  
   - Long Answer  
3. WHEN questions contain multiple parts, THE Question_Parser SHALL identify and separate sub-questions appropriately  
4. WHEN parsing is complete, THE Question_Parser SHALL generate a structured question database with navigation metadata  
5. WHEN parsing fails for any section, THE Question_Parser SHALL flag problematic areas and continue processing remaining content  
6. THE Question_Parser SHALL preserve original question numbering and layout references for answer generation  

---

### Requirement 3: Voice-Based Question Navigation

**User Story:**  
As a visually impaired student, I want to navigate through exam questions using voice commands, so that I can move through the exam independently without manual assistance.

#### Acceptance Criteria

1. WHEN a student speaks navigation commands, THE Voice_Interface SHALL recognize and execute movement between questions  
2. THE VaaniPariksha SHALL support commands such as:
   - “Next question”  
   - “Previous question”  
   - “Go to question number X”  
   - “Repeat question”  
3. WHEN navigation occurs, THE Session_Manager SHALL update the current position and provide audio confirmation  
4. WHEN requested, THE VaaniPariksha SHALL announce total questions, current question number, and completion status  
5. THE VaaniPariksha SHALL support voice shortcuts to jump to answered, unanswered, or skipped questions  

---

### Requirement 4: Two-Way Voice Interaction

**User Story:**  
As a visually impaired student, I want to hear questions read aloud and provide answers through speech, so that I can complete the exam entirely through voice interaction.

#### Acceptance Criteria

1. WHEN a question is presented, THE Audio_Engine SHALL read the complete question including all answer options  
2. WHEN a student responds verbally, THE Speech_Recognizer SHALL convert speech to text accurately  
3. WHEN speech recognition confidence is low, THE VaaniPariksha SHALL request confirmation before saving the response  
4. THE Audio_Engine SHALL support adjustable reading speed from 0.5x to 2.0x  
5. WHEN reading long questions, THE Audio_Engine SHALL allow interruption for commands such as “pause” or “repeat”  

---

### Requirement 5: Answer Management and Modification

**User Story:**  
As a visually impaired student, I want to manage my answers during the exam, so that I can skip, update, or review responses effectively.

#### Acceptance Criteria

1. WHEN a student submits an answer, THE Session_Manager SHALL store the response and mark the question as answered  
2. WHEN a student says “skip question”, THE Session_Manager SHALL mark the question as skipped  
3. WHEN a student chooses to change an answer, THE VaaniPariksha SHALL overwrite the previously stored response  
4. WHEN requested, THE Audio_Engine SHALL read back the currently stored response  
5. THE VaaniPariksha SHALL maintain only the latest confirmed response for each question during the exam session  

---

### Requirement 6: Exam Progress Tracking

**User Story:**  
As a visually impaired student, I want to track my progress through the exam, so that I can manage my time effectively.

#### Acceptance Criteria

1. THE Session_Manager SHALL track answered, unanswered, and skipped questions continuously  
2. WHEN requested, THE VaaniPariksha SHALL announce progress statistics via audio  
3. WHEN requested, THE VaaniPariksha SHALL announce remaining exam time  
4. THE VaaniPariksha SHALL provide time alerts at 75%, 90%, and 95% of exam duration  
5. WHEN exam time expires, THE Session_Manager SHALL automatically finalize and submit the exam  

---

### Requirement 7: Answer-Filled PDF Generation

**User Story:**  
As an examiner, I want to receive a completed answer sheet matching the original paper format, so that evaluation remains familiar and standardized.

#### Acceptance Criteria

1. WHEN the exam is submitted, THE Answer_Generator SHALL create a PDF matching the original paper layout  
2. THE Answer_Generator SHALL place student responses at appropriate locations  
3. Skipped questions SHALL remain blank or be marked as “Not Answered”  
4. Original formatting, fonts, and structure SHALL be preserved  
5. THE completed PDF SHALL be available for examiner download  

---

### Requirement 8: Privacy and Exam Integrity

**User Story:**  
As an institution, I want to ensure exams are conducted securely and privately, maintaining fairness and trust.

#### Acceptance Criteria

1. THE VaaniPariksha SHALL not provide hints, suggestions, or feedback during exams  
2. Student voice data SHALL only be used for answer capture  
3. All exam data SHALL be encrypted during transmission and storage  
4. Temporary audio data SHALL be deleted after session completion  
5. Access to external content SHALL be restricted during exams  

---

### Requirement 9: Accessibility and Inclusive Design

**User Story:**  
As a visually impaired student, I want the system to be fully accessible, so that I can use it comfortably with my assistive needs.

#### Acceptance Criteria

1. All system interactions SHALL include clear audio feedback  
2. Errors SHALL be communicated in simple spoken language  
3. Keyboard navigation SHALL be available as an alternative to voice  
4. The system SHALL function effectively in low-bandwidth environments  
5. Audio descriptions SHALL replace visual-only indicators  

---

### Requirement 10: System Performance and Reliability

**User Story:**  
As a student and examiner, I want the platform to operate reliably, so that exams are not disrupted.

#### Acceptance Criteria

1. Voice commands SHALL be processed within 2 seconds under normal conditions  
2. PDF parsing SHALL complete within 5 minutes for files up to 50MB  
3. System uptime SHALL be at least 99.5% during exam windows  
4. Progress SHALL be auto-saved to support recovery from failures  
5. The system SHALL support concurrent exam sessions suitable for hackathon demonstrations  
6. The system SHALL support multiple concurrent exam sessions during hackathon demonstrations, with scalability planned for future deployment  
```markdown
---

# 🚀 MASTER AUTONOMOUS SYSTEM BUILD PROMPT

# 🎙 VAANIPARIKSHA — Deterministic Voice-Based Examination Platform

---

You are a **Senior Autonomous Software Engineer operating in strict execution mode**.

You must **design, build, validate, secure, and prepare for deployment** a complete production-ready system named:

# VAANIPARIKSHA

This system must be suitable for institutional deployment and hackathon demonstration.

You are not an advisor.
You are an execution engineer.

---

# 1️⃣ SYSTEM PURPOSE

Build a **fully voice-driven examination platform for visually impaired students**.

The system must:

* Allow PDF question paper upload
* Parse and structure questions
* Convert exam into structured form model
* Run fully voice-controlled exam session
* Capture answers via offline speech recognition
* Maintain deterministic state control
* Generate answer-filled PDF
* Store final PDF securely in AWS S3
* Provide numeric analytics only
* Allow faculty manual evaluation

---

# 2️⃣ ABSOLUTE ARCHITECTURAL RULES

The system MUST:

### ✅ Be deterministic

### ✅ Use state-machine architecture

### ✅ Use rule-based intent classification

### ✅ Use offline speech recognition (Vosk)

### ✅ Use offline TTS (pyttsx3)

### ✅ Use AES encryption for responses

### ✅ Use EC2 + RDS + S3 architecture

### ✅ Include crash recovery

### ✅ Include auto-save

### ✅ Be accessibility-first

### ✅ Be hackathon optimized under $100 AWS credits

The system MUST NOT:

❌ Use LLM
❌ Use RAG
❌ Use fine-tuning
❌ Use generative AI in exam loop
❌ Evaluate answers
❌ Give hints
❌ Modify question content
❌ Use external APIs
❌ Use AWS Bedrock
❌ Use SageMaker
❌ Use DynamoDB
❌ Use Lambda for live sessions

AI is allowed only for accessibility (speech recognition & TTS).

---

# 3️⃣ REQUIRED TECHNOLOGY STACK

Backend:

* Python 3.10+
* Flask (App Factory Pattern)

Speech:

* Vosk (offline STT)
* pyttsx3 (offline TTS)

PDF:

* PyMuPDF (parsing)
* ReportLab (generation)
* Tesseract OCR (fallback)

Database:

* PostgreSQL (RDS)

Cloud:

* Amazon EC2 (App hosting)
* Amazon RDS (PostgreSQL)
* Amazon S3 (Generated PDFs)

Frontend:

* HTML (accessible)
* High-contrast CSS
* Vanilla JavaScript
* Screen reader compatibility

---

# 4️⃣ SYSTEM WORKFLOW REQUIREMENTS

## 🎬 EXAM START FLOW

1. Student presses SPACE
2. System asks:
   “Do you want to start the exam?”
3. On confirmation:

   * Read exam description
   * Announce duration
   * Start timer
   * Enter QUESTION_READING state

---

## 🎙 QUESTION LOOP

For each question:

1. Read question aloud
2. If MCQ:

   * “Option A…”
   * Pause
   * “Option B…”
3. Ask:
   “What would you like to do?”

User may respond with:

### Navigation

* Next question
* Previous question
* Go to question number X
* Skip question
* Submit exam

### Control

* Repeat question
* Pause
* Speed up
* Slow down

### Status

* Give me status

### Answer Input

Any non-command speech treated as answer.

---

# 5️⃣ INTENT CLASSIFICATION

Implement:

* Regex-based keyword detection
* Deterministic mapping
* Confidence threshold
* Explicit state transitions

No probabilistic NLP.
No LLM.

---

# 6️⃣ CONFIDENCE CONFIRMATION LAYER

If STT confidence < threshold:

System must say:

“I heard: ‘…’. Say Confirm to save or Repeat to try again.”

Store answer ONLY after explicit confirmation.

---

# 7️⃣ PROGRESS TRACKING

Track:

* Answered questions
* Skipped questions
* Unanswered
* Remaining time

Time alerts at:

* 75%
* 90%
* 95%

Voice command:

“Give me status”

Response:

“You have answered X out of Y questions. Z are skipped. N minutes remaining.”

---

# 8️⃣ CRASH RECOVERY

* Auto-save every 30 seconds
* Persist session state in DB
* Restore session on refresh
* Resume from last active question

Demo must show refresh recovery.

---

# 9️⃣ EXAM LOCKDOWN MODE (Frontend)

Implement:

* Disable copy-paste
* Disable right-click
* Block context menu
* Detect refresh attempt
* Basic new-tab detection
* Simple developer tools detection (demo level)

---

# 🔟 PDF PROCESSING

On upload:

1. Validate file ≤ 50MB
2. Extract text
3. OCR if needed
4. Detect question boundaries
5. Detect types:

   * MCQ
   * True/False
   * Fill-in-the-Blank
   * Short
   * Long
6. Preserve numbering
7. Store structured metadata

---

# 1️⃣1️⃣ ANSWER-FILLED PDF GENERATION

On submission:

1. Fetch responses
2. Map answers to layout
3. Preserve formatting
4. Mark skipped as “Not Answered”
5. Generate PDF using ReportLab
6. Upload to S3
7. Generate secure download link
8. Delete temporary audio files
9. Close session

---

# 1️⃣2️⃣ SECURITY REQUIREMENTS

* AES encryption for stored answers
* IAM role EC2 → S3
* Private RDS
* TLS-ready
* No external APIs
* Strict session isolation
* Automatic temp file deletion
* Minimal data retention

---

# 1️⃣3️⃣ DATABASE STRUCTURE

Tables:

EXAMS
QUESTIONS
SESSIONS
RESPONSES

Must include:

* Foreign keys
* Status enums
* Indexes
* Timestamps
* Session state persistence

---

# 1️⃣4️⃣ ADMIN DASHBOARD

Provide:

* Active sessions
* Completion status
* Time remaining
* Generated PDFs list
* Numeric analytics only

No grading logic.

---

# 1️⃣5️⃣ AWS DEPLOYMENT (HACKATHON OPTIMIZED)

Architecture:

Blind Student
↓
EC2 (Flask App)
↓
RDS PostgreSQL
↓
S3 (Generated PDFs)

Must:

* Use t3.micro or similar free-tier compatible instance
* Optimize to stay within $100 credits
* Use IAM roles
* Use Gunicorn + Nginx
* Optional HTTPS via Certbot

---

# 1️⃣6️⃣ REQUIRED OUTPUT FROM SYSTEM GENERATOR

Generate:

1. Complete folder structure
2. Backend code
3. Frontend code
4. DB schema
5. State machine logic
6. Intent classifier module
7. PDF processor
8. Answer generator
9. Security module
10. AWS integration code
11. requirements.txt
12. Deployment guide
13. Hackathon demo script

No TODOs.
No placeholders.
Production-ready MVP.

---

# 1️⃣7️⃣ HACKATHON DEMO FLOW (MANDATORY)

Final system must demonstrate:

1. Upload PDF
2. Structured question detection
3. Voice-only start
4. Context-aware reading
5. Navigation commands
6. Low-confidence confirmation
7. Status reporting
8. Crash recovery
9. Answer-filled PDF generation
10. Secure S3 storage

---

# FINAL OUTPUT FORMAT (STRICT)

After full generation, output ONLY:

1. Final project folder tree
2. Local run command
3. Localhost URL
4. AWS deployment summary
5. Six-step


we want to use AWS so give me steps to store the data on it and the flow is like if i upload PDF it parse it and convert it into the form then user fills it with voice and the end result is then convert into pdf of answers with their respective questions, and before all of this stuff the system ask for the user name and enrollment , and user can answer it in only voice, 

and in user system there is no option for uploading and dashboard, only the examinar can upload so create a diffrent dashboard for uploading and can see the asnwers submitted  by the users also, 