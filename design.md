# VaaniPariksha Design Document

## Overview

VaaniPariksha is an AI-powered, voice-based examination platform that enables visually impaired students to take examinations independently, without scribes or manual assistance. The system transforms traditional PDF-based question papers into interactive, voice-driven examination sessions where students can navigate questions, listen to content, and submit answers entirely through speech.

The design prioritizes accessibility, exam integrity, privacy, and real-world feasibility, aligning with inclusive education and public-impact goals.

---

## Architecture

### High-Level System Components

The platform is composed of five core components working together to deliver a secure and accessible examination experience.

---

### 1. PDF Processing Engine

**Responsibility:**  
Handles PDF upload, validation, parsing, and structure preservation.

**Sub-components:**
- **PDF Validator**  
  Validates file format, size (≤50MB), and basic document integrity.
- **Question Parser**  
  Extracts questions and detects question types using AI-based text analysis.
- **Metadata Extractor**  
  Preserves question numbering, layout references, and positional metadata for answer generation.

---

### 2. Voice Interface System

**Responsibility:**  
Manages all speech-based interactions between the student and the system.

**Sub-components:**
- **Audio Engine**  
  Converts text into natural speech with adjustable speed (0.5x–2.0x).
- **Speech Recognizer**  
  Converts spoken input into text with confidence estimation.
- **Command Processor**  
  Interprets navigation and control commands distinct from answer content.

---

### 3. Session Management Core

**Responsibility:**  
Maintains exam state, tracks progress, and stores student responses.

**Sub-components:**
- **Progress Tracker**  
  Tracks answered, unanswered, and skipped questions.
- **Response Manager**  
  Stores the latest confirmed answer for each question during the exam session.
- **Timer Controller**  
  Manages exam duration, alerts, and automatic submission.

---

### 4. Answer Generation Engine

**Responsibility:**  
Generates the final answer-filled PDF matching the original exam paper structure.

**Sub-components:**
- **Layout Mapper**  
  Maps student responses to original question positions.
- **PDF Generator**  
  Reconstructs the PDF using the original layout as a template.
- **Format Preserver**  
  Maintains original fonts, spacing, and formatting.

---

### 5. Security & Privacy Layer

**Responsibility:**  
Ensures data protection and examination integrity.

**Sub-components:**
- **Encryption Handler**  
  Encrypts all sensitive data at rest and in transit.
- **Access Controller**  
  Prevents access to external resources during exams.
- **System Event Logger**  
  Tracks system-level events for operational monitoring and integrity assurance.

---

## Data Flow


```
PDF Upload → Validation → Parsing → Question Database
                                         ↓
Student Login → Session Creation → Voice Interface ← Question Navigation
                                         ↓
Voice Commands → Speech Recognition → Response Storage
                                         ↓
Exam Completion → Answer Generation → PDF Download
```

---

## Component Design

### PDF Processing Engine

#### Question Parsing Workflow

1. **Text Extraction**  
   Extracts text using PDF parsing and OCR when required.
2. **Structure Detection**  
   Identifies question boundaries using numbering, spacing, and formatting cues.
3. **Question Type Classification**  
   Supports:
   - Multiple Choice Questions (MCQs)
   - Fill in the Blanks
   - True/False
   - Short Answer
   - Long Answer
4. **Sub-question Detection**  
   Separates multi-part questions (e.g., a, b, i, ii).
5. **Metadata Generation**  
   Generates navigation metadata and layout references.

**Error Handling:**  
If parsing fails for specific sections, those sections are flagged while remaining content continues to be processed.

---

### Voice Interface System

#### Audio Engine Design
- Natural text-to-speech output
- Adjustable reading speed
- Interruptible playback (pause, repeat, skip)
- Context-aware reading patterns for long or complex questions

#### Speech Recognition Design
- Confidence-based confirmation for ambiguous inputs
- Distinction between navigation commands and answers
- Noise filtering for improved accuracy
- Fallback to keyboard input when voice input fails

---

### Session Management Core

#### Session State Model


```javascript
SessionState = {
  examId: string,
  studentId: string,
  currentQuestion: number,
  questions: [
    {
      id: string,
      type: QuestionType,
      status: 'unanswered' | 'answered' | 'skipped',
      response: string | null,
      lastModified: timestamp
    }
  ],
  timeRemaining: number,
  startTime: timestamp
}
```


#### Response Handling
- Stores only the latest confirmed response per question
- Auto-saves session state every 30 seconds
- Restores session state after interruptions

---

### Answer Generation Engine

#### Layout Mapping Strategy
- Records exact answer positions during parsing
- Matches original fonts and spacing
- Ensures responses fit within allocated answer areas
- Handles overflow for long answers gracefully

#### PDF Reconstruction Process
1. Load original PDF as template
2. Insert answers at mapped positions
3. Preserve formatting and layout
4. Validate readability and structure

---

## User Experience Design

### Student Interaction Flow

#### Exam Start
1. Student authentication
2. Audio announcement of exam details
3. Brief voice-command tutorial
4. Confirmation to begin

#### Navigation
- Linear navigation by default
- Direct access using question numbers
- Status-based navigation (answered, skipped, unanswered)
- Answer review on request

#### Answer Submission
1. Question read aloud
2. Student responds verbally
3. System confirms captured response
4. Student confirms or corrects
5. Response is saved and progress updated

---

### Examiner Workflow

#### Exam Setup
1. Upload PDF question paper
2. Automatic validation and parsing
3. Exam ID generation
4. Optional preview of parsed structure

#### Evaluation
1. Select exam and student
2. Generate answer-filled PDF
3. Download for assessment

---

## Technical Specifications

### Performance Targets
- Voice command response: ≤2 seconds
- Question navigation: ≤1 second
- PDF parsing: ≤5 minutes (50MB)
- PDF generation: ≤30 seconds

### Scalability
- Supports multiple concurrent exam sessions for demonstration
- Architecture designed to scale for institutional use post-hackathon
- Encrypted storage per exam session

### Reliability
- 99.5% uptime during exams
- Automatic progress recovery
- Graceful failure handling

---

## Security Design

### Data Protection
- AES-256 encryption at rest
- TLS 1.3 encryption in transit
- Role-based access control
- Automatic deletion of temporary audio data

### Exam Integrity
- No hints, suggestions, or feedback
- No access to external content
- Session isolation per student
- PDF integrity verification

---

## Accessibility Features

### Inclusive Design Principles
- Audio-first interaction
- Keyboard-only operation support
- Clear spoken error messages
- Low-bandwidth optimization

### Assistive Technology Compatibility
- Screen reader compatibility (JAWS, NVDA, VoiceOver)
- Flexible microphone and speaker support
- Works alongside existing accessibility tools

---

## Error Handling Strategy

### PDF Errors
- Clear validation messages
- Partial parsing with flagged sections
- Corruption detection and retry

### Voice Errors
- Automatic retries
- Input clarification prompts
- Keyboard fallback

### Session Errors
- Auto-restore after connection loss
- Graceful submission on time expiry
- Conflict prevention for concurrent sessions

---

## Testing Strategy

### Functional Testing
- PDF parsing accuracy
- Voice command handling
- Navigation consistency
- Answer PDF fidelity

### Accessibility Testing
- Voice-only exam simulation
- Screen reader compatibility
- Keyboard navigation
- Low-vision accommodation

### Performance & Security Testing
- Load and stress testing
- Network variability testing
- Encryption validation
- Access control testing

---

## Deployment Architecture

### Infrastructure
- Load-balanced application servers
- Encrypted relational database
- Secure file storage for PDFs
- Monitoring and alerting systems

### Maintenance
- Automated backups
- Health monitoring
- Performance metrics
- Error tracking

---

## Future Enhancements

### Phase 2
- Multi-language support
- Support for mathematical notation
- Improved diagram handling
- Native mobile application

### Integrations
- Learning Management Systems (LMS)
- Institution-approved examination monitoring systems
- Analytics dashboards
- Public APIs for institutional use

---

## Correctness Properties

### Property 1: PDF Processing Integrity
Preserves question structure and extractable content for all valid PDFs.

### Property 2: Voice Command Consistency
Ensures navigation commands do not alter stored responses.

### Property 3: Answer Integrity
Guarantees that only intended answers are stored and retrievable.

### Property 4: Progress Accuracy
Ensures answered, skipped, and unanswered counts are always correct.

### Property 5: PDF Fidelity
Maintains original layout and accurately places responses.

### Property 6: Security Compliance
Enforces encryption, data deletion, and exam isolation.

### Property 7: Performance Guarantees
Meets defined response time and reliability thresholds.

---

## Implementation Framework

### Technology Stack

- Backend: Python (Flask)
- Voice (Speech-to-Text): Vosk (offline, open-source)
- Voice (Text-to-Speech): pyttsx3 (offline, open-source)
- PDF Processing: PyMuPDF (fitz) for parsing, ReportLab for PDF generation
- OCR (if needed): Tesseract OCR
- Database: PostgreSQL (local instance for hackathon demonstration)
- Frontend: HTML + JavaScript (Accessibility-first, voice-driven UI)
- Deployment: Flask application running locally for hackathon demo, with cloud deployment as a future option



---

## Development Phases

### Phase 1: Architecture & Flow Design
- Finalize user journey for visually impaired students
- Define voice commands and navigation logic
- Establish system architecture and data flow

### Phase 2: Core Exam Interaction
- PDF upload and basic question extraction
- Text-to-speech for reading questions
- Voice-based navigation between questions

### Phase 3: Answer Capture & Progress Tracking
- Speech-to-text answer capture
- Confirmation and correction flow
- Track answered, skipped, and remaining questions

### Phase 4: Answer PDF Generation & Demo
- Generate answer-filled PDF
- End-to-end demo using a sample exam paper
- Accessibility validation and demo polish

