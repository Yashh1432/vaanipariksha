# Use Python 3.10 slim as base image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
# - espeak for offline TTS (if ever needed on server, though frontend Web Speech API is used)
# - wget and unzip for downloading vosk model
RUN apt-get update && apt-get install -y \
    espeak \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download Vosk small english model if it's not provided in the repo
RUN mkdir -p models_vosk && \
    cd models_vosk && \
    wget -q https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip && \
    unzip -q vosk-model-small-en-us-0.15.zip && \
    rm vosk-model-small-en-us-0.15.zip

# Copy application source code
COPY . .

# Ensure necessary directories exist
RUN mkdir -p uploads generated_pdfs temp_audio logs

# Expose port (Render sets this dynamically, but usually 10000)
ENV PORT=10000
EXPOSE 10000

# Set Python Path and default environment
ENV PYTHONPATH=/app
ENV VOSK_MODEL_PATH=/app/models_vosk/vosk-model-small-en-us-0.15

# Command to run Gunicorn
CMD ["sh", "-c", "gunicorn -w 1 --threads 2 -b 0.0.0.0:${PORT:-10000} 'backend.app:create_app()'"]

