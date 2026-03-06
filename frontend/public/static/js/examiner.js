/**
 * examiner.js — Examiner dashboard logic.
 *
 * Handles:
 *  - Stats card population
 *  - Exam list table
 *  - PDF upload form (with subject_code + description)
 *  - Submitted sessions table with Download PDF buttons
 *  - Auto-refresh every 30 seconds
 */

'use strict';

const API = {
    stats:       '/api/admin/stats',
    exams:       '/api/admin/exams',
    sessions:    '/api/admin/sessions',
    completed:   '/api/admin/sessions/completed',
};

// ── Boot ──────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadAll();
    setInterval(loadAll, 30_000);   // refresh every 30 s
    initUploadForm();
});

async function loadAll() {
    await Promise.all([loadStats(), loadExams(), loadCompleted()]);
}

// ── Stats ─────────────────────────────────────────────────────────────────
async function loadStats() {
    try {
        const data = await fetchJSON(API.stats);
        setText('totalExams',       data.total_exams);
        setText('totalSessions',    data.total_sessions);
        setText('activeSessions',   data.active_sessions);
        setText('completedSessions',data.completed_sessions);
    } catch { /* silently fail on stats */ }
}

// ── Exams table ───────────────────────────────────────────────────────────
async function loadExams() {
    try {
        const data = await fetchJSON(API.exams);
        const tbody = document.getElementById('examsBody');
        if (!data.exams || data.exams.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:32px;">No exams uploaded yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.exams.map(e => {
            const studentUrl = `${window.location.origin}/?exam=${e.id}`;
            return `<tr>
                <td><strong>${esc(e.title)}</strong><br><span style="font-size:0.8rem;color:var(--text-muted)">${esc(e.description || '')}</span></td>
                <td>${esc(e.subject_code || '—')}</td>
                <td>${e.total_questions}</td>
                <td>${e.duration_minutes} min</td>
                <td>${fmtDate(e.parsed_at || e.created_at)}</td>
                <td>
                    <a href="${studentUrl}" target="_blank" style="font-size:0.82rem;color:var(--accent-primary);word-break:break-all;">${studentUrl}</a>
                    <button class="btn btn-secondary" style="margin-left:8px;padding:3px 10px;font-size:0.78rem;"
                            onclick="copyText('${studentUrl}')">Copy</button>
                </td>
            </tr>`;
        }).join('');
    } catch (err) {
        document.getElementById('examsBody').innerHTML =
            '<tr><td colspan="6" style="text-align:center;color:#e74c3c;padding:24px;">Error loading exams.</td></tr>';
    }
}

// ── Completed sessions table ───────────────────────────────────────────────
async function loadCompleted() {
    try {
        const data = await fetchJSON(API.completed);
        const tbody = document.getElementById('submissionsBody');
        if (!data.sessions || data.sessions.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:32px;">No submissions yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.sessions.map(s => {
            const dlBtn = s.download_url
                ? `<a href="${s.download_url}" class="btn btn-primary" style="padding:4px 14px;font-size:0.82rem;" target="_blank">⬇ PDF</a>`
                : `<span style="color:var(--text-muted);font-size:0.82rem;">Not generated</span>`;
            return `<tr>
                <td><strong>${esc(s.student_name)}</strong></td>
                <td>${esc(s.student_id || '—')}</td>
                <td>${esc(s.exam_title)}</td>
                <td style="color:var(--accent-secondary)">${s.answered ?? s.answered_count ?? '—'}</td>
                <td style="color:var(--accent-warning)">${s.skipped ?? s.skipped_count ?? '—'}</td>
                <td>${fmtDate(s.end_time)}</td>
                <td>${dlBtn}</td>
            </tr>`;
        }).join('');
    } catch {
        document.getElementById('submissionsBody').innerHTML =
            '<tr><td colspan="7" style="text-align:center;color:#e74c3c;padding:24px;">Error loading submissions.</td></tr>';
    }
}

// ── Upload form ───────────────────────────────────────────────────────────
function initUploadForm() {
    const fileInput   = document.getElementById('fileInput');
    const uploadZone  = document.getElementById('uploadZone');
    const examSettings= document.getElementById('examSettings');
    const selectedFile= document.getElementById('selectedFile');
    const uploadForm  = document.getElementById('uploadForm');
    const uploadProgress = document.getElementById('uploadProgress');
    const progressFill= document.getElementById('progressFill');
    const parseResults= document.getElementById('parseResults');
    const resultStats = document.getElementById('resultStats');
    const examLink    = document.getElementById('examLink');

    // Click / drag-drop
    uploadZone.addEventListener('click', () => fileInput.click());
    uploadZone.addEventListener('keydown', e => { if (e.key === 'Enter' || e.code === 'Space') fileInput.click(); });
    uploadZone.addEventListener('dragover',  e => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
    uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
    uploadZone.addEventListener('drop', e => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');
        if (e.dataTransfer.files[0]) { fileInput.files = e.dataTransfer.files; fileInput.dispatchEvent(new Event('change')); }
    });
    fileInput.addEventListener('change', () => {
        if (!fileInput.files[0]) return;
        selectedFile.textContent = `Selected: ${fileInput.files[0].name} (${(fileInput.files[0].size / 1048576).toFixed(1)} MB)`;
        examSettings.style.display = '';
        parseResults.style.display = 'none';
    });

    // Submit
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const file = fileInput.files[0];
        if (!file) return showToast('Please select a PDF first.', 'error');

        const title    = document.getElementById('examTitle').value.trim();
        const duration = document.getElementById('examDuration').value;
        const code     = document.getElementById('subjectCode').value.trim();
        const desc     = document.getElementById('examDescription').value.trim();
        if (!title) return showToast('Please enter an exam title.', 'error');

        examSettings.style.display = 'none';
        uploadProgress.style.display = '';
        progressFill.style.width = '30%';

        const fd = new FormData();
        fd.append('file', file);
        fd.append('title', title);
        fd.append('duration', duration);
        fd.append('subject_code', code);
        fd.append('description', desc);

        try {
            progressFill.style.width = '60%';
            const res  = await fetch('/api/upload', { method: 'POST', body: fd });
            const data = await res.json();
            progressFill.style.width = '100%';
            uploadProgress.style.display = 'none';

            if (!res.ok || data.error) {
                showToast(data.error || 'Upload failed.', 'error');
                examSettings.style.display = '';
                return;
            }

            // Show result
            const exam = data.exam;
            const types = data.question_types || {};
            const typeSummary = Object.entries(types).map(([k,v]) => `${v} ${k.replace('_',' ')}`).join(' · ') || 'N/A';
            resultStats.innerHTML = `
                <p style="margin:0 0 4px;">📋 <strong>${data.questions_parsed}</strong> questions detected</p>
                <p style="margin:0 0 4px;color:var(--text-secondary);font-size:0.9rem;">Types: ${typeSummary}</p>
                <p style="margin:0;color:var(--text-secondary);font-size:0.9rem;">Duration: ${exam.duration_minutes} min · Marks: ${exam.total_marks || '—'}</p>
            `;
            const url = `${window.location.origin}/?exam=${exam.id}`;
            examLink.href        = url;
            examLink.textContent = url;
            parseResults.style.display = '';

            showToast('Exam uploaded and parsed!', 'success');
            loadAll();   // refresh tables
        } catch {
            uploadProgress.style.display = 'none';
            examSettings.style.display   = '';
            showToast('Network error during upload.', 'error');
        }
    });
}

// ── Helpers ───────────────────────────────────────────────────────────────
async function fetchJSON(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(res.statusText);
    return res.json();
}

function setText(id, val)  { const el = document.getElementById(id); if (el) el.textContent = val ?? '—'; }
function esc(str)          { return String(str || '').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
function fmtDate(iso)      { if (!iso) return '—'; try { return new Date(iso).toLocaleString(); } catch { return iso; } }
function copyText(text)    { navigator.clipboard.writeText(text).then(() => showToast('Copied!', 'success')); }
window.copyText = copyText;

// Global reference exported for the inline onclick in examiner.html
window.copyExamLink = () => {
    const el = document.getElementById('examLink');
    if (el) copyText(el.href);
};
