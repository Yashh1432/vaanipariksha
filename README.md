# VaaniPariksha — Voice-Based Examination Platform

VaaniPariksha is a specialized voice-driven examination platform designed for visually impaired students. It uses a purely deterministic state machine with offline speech-to-text (Vosk) and text-to-speech (Web Speech API) to conduct exams with maximum accessibility and zero hallucinations.

## Key Features
*   **Fully Voice Driven:** 100% of the exam experience for the student is conducted via voice.
*   **Offline STT:** Uses Vosk for privacy-focused, offline speech processing.
*   **Role-Split Architecture:** Distinct student (voice-only) and examiner (dashboard) interfaces.
*   **PDF Generation:** Automatically generates answer sheets mapping student voice responses to standard forms for examiners.
*   **Crash Recovery:** Auto-saves progress to MongoDB. Students can easily recover crashed exams.

## Deployment Architecture 

Currently configured for:
1.  **Frontend (Vercel):** The UI is refactored into a fully static decoupled web application placed in `frontend/public`. The `vercel.json` automatically redirects all `/api` calls to the Render backend.
2.  **Backend (Render Web Service):** The Flask application is wrapped in a `Dockerfile` to support heavy system-level dependencies like `espeak` and Vosk. 
3.  **Database (MongoDB Atlas):** Application models (`Exam`, `Question`, `Session`, `Response`) and generated PDFs (via GridFS) are stored persistently in MongoDB.

### Vercel Deployment
Simply connect this repository to Vercel. Vercel will automatically read `vercel.json` and deploy the `frontend/public/` directory as a static site.

> **Note:** Make sure to update the Vercel rewrite `destination` in `vercel.json` with your actual Render backend URL once the Render app is deployed.

### Render Deployment
Connect this repository to Render and deploy using the `render.yaml` configuration (Infrastructure as Code) or point it manually to the provided `Dockerfile`. Render will automatically pull the Vosk language model and set up the Gunicorn server.

### Environment Variables
For your deployment, you must set these environment variables (in Render):
*   `MONGO_URI` (Required for database operations. Your MongoDB Atlas connection string).
*   `SECRET_KEY` (Flask generic secret key).
*   `ENCRYPTION_KEY` (For encrypting database data).

## Development Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add Vosk Model
# Download the model from https://alphacephei.com/vosk/models and extract it to models_vosk/vosk-model-small-en-us-0.15

# 3. Add your MONGO_URI string to .env
# MONGO_URI="mongodb+srv://<username>:<password>@cluster.mongodb.net/vaanipariksha_db"

# 4. Start Server
python backend/app.py
```
