/**
 * VaaniPariksha — Dashboard Page Logic
 * Fetches and displays admin stats, sessions, and exams.
 */
(function () {
    async function loadStats() {
        try {
            const res = await fetch('/api/admin/stats');
            const data = await res.json();
            document.getElementById('totalExams').textContent = data.total_exams;
            document.getElementById('totalSessions').textContent = data.total_sessions;
            document.getElementById('activeSessions').textContent = data.active_sessions;
            document.getElementById('completedSessions').textContent = data.completed_sessions;
        } catch (e) { console.error('Failed to load stats', e); }
    }

    async function loadSessions() {
        try {
            const res = await fetch('/api/admin/sessions');
            const data = await res.json();
            const tbody = document.getElementById('sessionsBody');

            if (data.sessions.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:var(--text-muted); padding:40px;">No sessions yet. Upload an exam to get started.</td></tr>';
                return;
            }

            tbody.innerHTML = data.sessions.map(s => {
                const total = s.total_questions || 1;
                const answered = s.answered_count || 0;
                const skipped = s.skipped_count || 0;
                const timeLeft = s.time_remaining_seconds ? `${Math.floor(s.time_remaining_seconds / 60)}m` : '—';
                const statusClass = s.status === 'active' ? 'active' : s.status === 'completed' ? 'completed' : 'paused';

                return `<tr>
                    <td>${s.student_name}</td>
                    <td>${s.exam_title}</td>
                    <td><span class="status-badge ${statusClass}">${s.status}</span></td>
                    <td>
                        <div style="font-weight: 500;">Attended: ${answered} / ${total}</div>
                        <div style="font-size: 0.8rem; color: var(--text-muted);">Skipped: ${skipped}</div>
                    </td>
                    <td>${timeLeft}</td>
                    <td>
                        ${s.generated_pdf_path ? `<a href="/api/exam/${s.id}/download" class="btn btn-sm btn-secondary">📥 Download PDF Form</a>` : '—'}
                    </td>
                </tr>`;
            }).join('');

        } catch (e) {
            console.error('Failed to load sessions', e);
        }
    }

    async function loadExams() {
        try {
            const res = await fetch('/api/exams');
            const data = await res.json();
            const tbody = document.getElementById('examsBody');

            if (data.exams.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted); padding:40px;">No exams uploaded yet.</td></tr>';
                return;
            }

            tbody.innerHTML = data.exams.map(e => {
                const date = new Date(e.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
                return `<tr>
                    <td style="font-weight:500;">${e.title}</td>
                    <td>${e.total_questions}</td>
                    <td>${e.duration_minutes} min</td>
                    <td style="color:var(--text-muted);">${date}</td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="startQuickExam('${e.id}')">🎙 Start</button>
                    </td>
                </tr>`;
            }).join('');

        } catch (e) {
            console.error('Failed to load exams', e);
        }
    }

    // Quick start exam from dashboard
    window.startQuickExam = async function (examId) {
        try {
            const res = await fetch('/api/exam/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ exam_id: examId, student_name: 'Student' }),
            });
            const data = await res.json();
            if (data.success) {
                window.location.href = `/exam/${data.session.id}`;
            } else {
                showToast(data.error || 'Failed to start exam', 'error');
            }
        } catch (err) {
            showToast('Failed to start exam', 'error');
        }
    };

    // Initialize
    loadStats();
    loadSessions();
    loadExams();

    // Auto-refresh every 10 seconds
    setInterval(() => {
        loadStats();
        loadSessions();
    }, 10000);
})();
