## Project Log - VANI_PARIKSHA

- **Date**: 2026-02-28
- **Summary**: Initial project setup and dependency definition.
- **Details**:
  - Created and configured `requirements.txt` with core dependencies:
    - **Web framework**: `flask`, `flask-cors`, `werkzeug`, `Flask-Caching`
    - **Environment & security**: `python-dotenv`, `cryptography`
    - **PDF & image processing**: `PyMuPDF`, `reportlab`, `Pillow`, `pytesseract`
    - **Voice (offline)**: `vosk`, `pyttsx3`
    - **Database**: `flask-sqlalchemy`, `psycopg2-binary`
  - Established the foundation for a Flask-based application with PDF, voice, and PostgreSQL integrations.

- **Date**: 2026-02-28
- **Summary**: Security hardening, voice intent tests, AWS planning, and UI/UX refinements.
- **Details**:
  - Implemented at-rest AES-style encryption for exam responses:
    - Added a shared encryption handler keyed from `ENCRYPTION_KEY` in config/env.
    - On answer save, answers are stored both in plain text (for active-session use) and in encrypted form.
    - On exam completion, plain-text answers are scrubbed from the database while encrypted copies remain for secure storage and PDF generation.
  - Updated the answer-PDF generation pipeline to transparently decrypt encrypted answers when needed.
  - Added initial automated tests for the rule-based voice intent classifier to validate navigation, control, confirmation, and answer-detection behavior.
  - Expanded `logs/plan.txt` with a detailed AWS deployment checklist covering S3, RDS, EC2, Nginx/TLS, environment wiring, and monitoring within the hackathon budget.
  - Reviewed and refined the existing dark, glassmorphic UI/UX for the upload page, admin dashboard, and exam interface, keeping a11y features like high-contrast mode, keyboard focus styles, and clear status messaging.
  - Verified that runtime logs are being written to `logs/vaanipariksha.log` via the rotating logger for key events (startup, uploads, exam start, and exam access).

> This file will be updated with new dated entries as we make further changes to the project.
