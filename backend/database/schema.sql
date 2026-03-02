-- VaaniPariksha Database Schema (PostgreSQL)
-- Run: psql -U postgres -c "CREATE DATABASE vaanipariksha_db;"
-- Then: psql -U postgres -d vaanipariksha_db -f schema.sql

-- Enums
DO $$ BEGIN
    CREATE TYPE exam_status AS ENUM ('uploaded', 'parsing', 'parsed', 'error');
EXCEPTION WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE session_status AS ENUM ('active', 'paused', 'completed', 'crashed');
EXCEPTION WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE question_type AS ENUM ('mcq', 'fill_blank', 'true_false', 'short_answer', 'long_answer');
EXCEPTION WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE response_status AS ENUM ('unanswered', 'answered', 'skipped');
EXCEPTION WHEN duplicate_object THEN null;
END $$;

-- Exams table
CREATE TABLE IF NOT EXISTS exams (
    id VARCHAR(36) PRIMARY KEY,
    title VARCHAR(255) NOT NULL DEFAULT 'Untitled Exam',
    original_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    total_questions INTEGER DEFAULT 0,
    total_marks INTEGER,
    duration_minutes INTEGER DEFAULT 60,
    status VARCHAR(20) DEFAULT 'parsed',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Questions table
CREATE TABLE IF NOT EXISTS questions (
    id VARCHAR(36) PRIMARY KEY,
    exam_id VARCHAR(36) NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    question_number INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    question_type VARCHAR(20) NOT NULL,
    marks INTEGER,
    parent_question_id VARCHAR(36) REFERENCES questions(id) ON DELETE CASCADE,
    options_json TEXT,
    sub_label VARCHAR(10),
    page_number INTEGER,
    position_json TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_questions_exam_id ON questions(exam_id);
CREATE INDEX IF NOT EXISTS idx_questions_parent ON questions(parent_question_id);

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    id VARCHAR(36) PRIMARY KEY,
    exam_id VARCHAR(36) NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    student_name VARCHAR(255) NOT NULL DEFAULT 'Student',
    current_question_index INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'active',
    start_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    end_time TIMESTAMP WITH TIME ZONE,
    time_remaining_seconds INTEGER,
    tts_rate INTEGER DEFAULT 150,
    answered_count INTEGER DEFAULT 0,
    skipped_count INTEGER DEFAULT 0,
    unanswered_count INTEGER DEFAULT 0,
    state_snapshot_json TEXT,
    generated_pdf_path VARCHAR(512),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_auto_save TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_sessions_exam_id ON sessions(exam_id);

-- Responses table
CREATE TABLE IF NOT EXISTS responses (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    question_id VARCHAR(36) NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    answer_text TEXT,
    answer_encrypted TEXT,
    confidence_score FLOAT,
    is_confirmed BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'unanswered',
    attempt_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT uq_session_question UNIQUE (session_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_responses_session_id ON responses(session_id);
CREATE INDEX IF NOT EXISTS idx_responses_question_id ON responses(question_id);
