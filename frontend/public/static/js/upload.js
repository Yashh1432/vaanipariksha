/**
 * VaaniPariksha — Upload Page Logic
 * Handles drag-drop, file selection, upload, and parsing flow.
 */
(function () {
    const uploadZone = document.getElementById('uploadZone');
    const fileInput = document.getElementById('fileInput');
    const uploadForm = document.getElementById('uploadForm');
    const examSettings = document.getElementById('examSettings');
    const uploadProgress = document.getElementById('uploadProgress');
    const parseResults = document.getElementById('parseResults');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    const selectedFileEl = document.getElementById('selectedFile');

    let selectedFile = null;

    // --- Drag & Drop ---
    uploadZone.addEventListener('click', () => fileInput.click());
    uploadZone.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); }
    });

    ['dragenter', 'dragover'].forEach(event => {
        uploadZone.addEventListener(event, (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
    });
    ['dragleave', 'drop'].forEach(event => {
        uploadZone.addEventListener(event, (e) => { e.preventDefault(); uploadZone.classList.remove('drag-over'); });
    });

    uploadZone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) handleFile(files[0]);
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) handleFile(fileInput.files[0]);
    });

    function handleFile(file) {
        if (!file.name.toLowerCase().endsWith('.pdf')) {
            showToast('Only PDF files are accepted.', 'error');
            return;
        }
        if (file.size > 50 * 1024 * 1024) {
            showToast('File size exceeds 50MB limit.', 'error');
            return;
        }
        selectedFile = file;
        selectedFileEl.textContent = `📎 ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
        document.getElementById('examTitle').value = file.name.replace('.pdf', '').replace(/[_-]/g, ' ');
        examSettings.style.display = 'block';
        uploadZone.style.display = 'none';
        showToast('PDF selected! Configure exam settings and upload.', 'success');
    }

    // --- Upload ---
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!selectedFile) { showToast('Please select a PDF file.', 'error'); return; }

        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('title', document.getElementById('examTitle').value || 'Untitled Exam');
        formData.append('duration', document.getElementById('examDuration').value || '60');

        examSettings.style.display = 'none';
        uploadProgress.style.display = 'block';

        // Simulate progress
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress = Math.min(progress + Math.random() * 15, 90);
            progressFill.style.width = progress + '%';
        }, 300);

        try {
            progressText.textContent = 'Uploading PDF...';
            const response = await fetch('/api/upload', { method: 'POST', body: formData });
            const data = await response.json();

            clearInterval(progressInterval);
            progressFill.style.width = '100%';
            progressText.textContent = 'Parsing complete!';

            if (!response.ok) {
                throw new Error(data.error || 'Upload failed');
            }

            // Show results
            setTimeout(() => {
                uploadProgress.style.display = 'none';
                displayResults(data);
            }, 500);

        } catch (err) {
            clearInterval(progressInterval);
            uploadProgress.style.display = 'none';
            examSettings.style.display = 'block';
            showToast(err.message, 'error');
        }
    });

    function displayResults(data) {
        parseResults.style.display = 'block';
        const stats = document.getElementById('resultStats');
        const types = data.question_types || {};

        let html = `<div class="parse-stat"><span class="parse-stat-label">Total Questions</span><span class="parse-stat-value">${data.questions_parsed}</span></div>`;
        for (const [type, count] of Object.entries(types)) {
            const label = type.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase());
            html += `<div class="parse-stat"><span class="parse-stat-label">${label}</span><span class="parse-stat-value">${count}</span></div>`;
        }
        html += `<div class="parse-stat"><span class="parse-stat-label">Exam Title</span><span class="parse-stat-value">${data.exam.title}</span></div>`;
        html += `<div class="parse-stat"><span class="parse-stat-label">Duration</span><span class="parse-stat-value">${data.exam.duration_minutes} min</span></div>`;
        stats.innerHTML = html;

        // Start exam button
        document.getElementById('startExamBtn').addEventListener('click', async () => {
            try {
                const res = await fetch('/api/exam/start', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        exam_id: data.exam.id,
                        student_name: 'Student'
                    }),
                });
                const sessionData = await res.json();
                if (sessionData.success) {
                    window.location.href = `/exam/${sessionData.session.id}`;
                } else {
                    showToast(sessionData.error || 'Failed to start exam', 'error');
                }
            } catch (err) {
                showToast('Failed to start exam session.', 'error');
            }
        });
    }
})();
