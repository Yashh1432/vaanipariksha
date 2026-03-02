# VaaniPariksha

VaaniPariksha is an AI-powered, deterministic, fully voice-driven examination platform designed specifically for visually impaired students. It allows students to take exams completely independently without relying on scribes, while ensuring institutional-grade integrity, security, and a seamless audial experience.

## Core Capabilities
- **Complete Voice Control:** Students can start the exam, navigate through questions, request repeats, pause, answer, and submit using offline voice commands.
- **Intelligent Parser:** Reconstructs uploaded PDF question papers into interactive exam models supporting multiple-choice, subjective, and true/false questions.
- **Answer PDF Generation:** Transcribes the recorded audio commands logically and generates an answer-filled PDF replicating the actual exam design.
- **Separate Examiner Board:** A dedicated portal for examiners to upload questions, monitor active sessions, and download graded PDFs for manual evaluation.
- **Crash Recovery & Auto-save:** The session logic automatically tracks skipped vs answered statuses and securely backs them up to database continuously to recover smoothly from crashes.
- **Absolute Privacy (No Generative AI logic during exams):** Answers are safely processed without sending the responses to public LLMs or modifying question intents, ensuring rigorous testing environments.

## Tech Stack
- **Backend Framework:** Python Flask
- **Speech Engine:** Vosk API (Offline Speech-to-Text), `pyttsx3` (Offline Text-to-Speech)
- **Document Processing:** PyMuPDF (PDF Parser), ReportLab (PDF Generation), Tesseract (OCR Fallback)
- **Storage & Infrastructure:** Amazon EC2, Amazon RDS (PostgreSQL), Amazon S3
- **Frontend Core:** Vanilla HTML JS + CSS, optimized for screen-reader compatibility and keyboard usability.

## Prerequisites
- Python 3.10+
- Vosk Language Model (installed in the project root or system path)
- AWS Credentials configured (if aiming to run cloud-sync features)
- PostgreSQL database

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Yashh1432/VaaniPariksha.git
   cd VaaniPariksha
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Rename `.env.example` to `.env` and fill out your PostgreSQL credentials and AWS API keys:
   ```env
   DB_HOST=your-rds-endpoint
   DB_USER=your-db-user
   ...
   ```

4. **Run the Application:**
   ```bash
   python run.py
   ```
   The application will be accessible at `http://localhost:5000`.

## Architecture Note
This project employs a robust state machine mechanism handling various exam states (Question Reading, Paused, Awaiting Answer Confirmation). It is deterministic, rule-based, and relies wholly on offline tools for evaluation capture.
