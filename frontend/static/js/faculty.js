/**
 * faculty.js  –  Faculty Portal Logic
 * Dashboard, Sessions, Live Attendance, QR Code
 */

// ── Auth guard ─────────────────────────────────────────────────
let currentUser = null;

async function checkAuth() {
  const res  = await fetch('/api/auth/me', { credentials: 'include' });
  const data = await res.json();
  if (!res.ok || !['faculty','admin'].includes(data.role)) {
    window.location.href = '/'; return;
  }
  currentUser = data;
  // Load profile
  const prof = await apiFetch('/api/faculty/profile');
  if (prof) {
    const initials = prof.name.split(' ').map(w=>w[0]).join('').slice(0,2).toUpperCase();
    document.getElementById('facAvatar').textContent  = initials;
    document.getElementById('facName').textContent    = prof.name;
    document.getElementById('facDept').textContent    = prof.department || 'Faculty';
    document.getElementById('dashGreeting').textContent = `Welcome, ${prof.name.split(' ')[0]} 👋`;
  }
}
checkAuth();

// ── Sidebar navigation ─────────────────────────────────────────
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    item.classList.add('active');
    document.getElementById(item.dataset.tab).classList.add('active');
    if (item.dataset.tab === 'sessions-tab')  { loadSessions(); loadClassroomsForSelect('sessClassroom'); }
    if (item.dataset.tab === 'students-tab')  loadStudents();
    if (item.dataset.tab === 'dashboard-tab') loadDashboard();
    if (item.dataset.tab === 'timetable-tab') loadMyTimetable();
  });
});

// Collapsible
document.querySelectorAll('.toggle-header').forEach(hdr => {
  hdr.addEventListener('click', () => {
    hdr.classList.toggle('open');
    document.getElementById(hdr.dataset.target).classList.toggle('open');
  });
});

document.getElementById('logoutBtn').addEventListener('click', async () => {
  await fetch('/api/auth/logout', { method:'POST', credentials:'include' });
  window.location.href = '/';
});

// ── Dashboard ──────────────────────────────────────────────────
async function loadDashboard() {
  const sessions = await apiFetch('/api/faculty/sessions');
  if (!sessions) return;

  const total  = sessions.length;
  const active = sessions.filter(s => !s.ended_at).length;
  const totalAttendance = sessions.reduce((sum, s) => sum + (s.attendance_count || 0), 0);

  document.getElementById('fac-total-sessions').textContent    = total;
  document.getElementById('fac-active-sessions').textContent   = active;
  document.getElementById('fac-total-attendance').textContent  = totalAttendance;

  // Active session cards
  const activeSessions = sessions.filter(s => !s.ended_at);
  const list = document.getElementById('activeSessionsList');
  if (!activeSessions.length) {
    list.innerHTML = '<p class="empty-text">No active sessions right now. Start one below ↓</p>';
  } else {
    list.innerHTML = activeSessions.map(s => `
      <div class="active-session-card">
        <div class="sess-info">
          <div class="sess-subject">${s.subject}</div>
          <div class="sess-meta">${s.classroom_name} &nbsp;·&nbsp; Session ID: <span class="sess-id-badge">#${s.id}</span></div>
        </div>
        <div class="sess-count">
          <div class="sess-count-num">${s.attendance_count || 0}</div>
          <div class="sess-count-label">Present</div>
        </div>
        <div class="sess-actions">
          <button class="btn-table-action accent" onclick="generateQR(${s.id},'${s.subject}')">📱 QR</button>
          <button class="btn-table-action green" onclick="viewLive(${s.id},'${s.subject}')">👁 Live</button>
          <button class="btn-table-action danger" onclick="endSession(${s.id})">⏹ End</button>
        </div>
      </div>
    `).join('');
  }
}

// Quick start
document.getElementById('refreshDashBtn').addEventListener('click', loadDashboard);
loadClassroomsForSelect('quickClassroom');
loadDashboard();

document.getElementById('quickStartBtn').addEventListener('click', async () => {
  const classroom_id = document.getElementById('quickClassroom').value;
  const subject      = document.getElementById('quickSubject').value.trim();
  const msg          = document.getElementById('quickStartMsg');
  if (!classroom_id || !subject) { showMsg(msg,'error','Select classroom and enter subject'); return; }
  const data = await apiFetch('/api/faculty/sessions','POST',{ classroom_id:parseInt(classroom_id), subject });
  if (data) {
    showMsg(msg,'success',`✓ Session started! Share Session ID #${data.session_id} with students`);
    document.getElementById('quickSubject').value = '';
    loadDashboard();
  }
});

// ── Sessions ───────────────────────────────────────────────────
async function loadSessions() {
  const sessions = await apiFetch('/api/faculty/sessions');
  if (!sessions) return;
  const tbody = document.getElementById('sessionsBody');
  if (!sessions.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No sessions yet</td></tr>'; return;
  }
  tbody.innerHTML = sessions.map(s => `
    <tr>
      <td><span class="sess-id-badge">#${s.id}</span></td>
      <td>${s.subject}</td>
      <td>${s.classroom_name}</td>
      <td>${fmtDate(s.started_at)}</td>
      <td>${s.attendance_count || 0}</td>
      <td>${s.ended_at ? '<span class="sess-ended">Ended</span>' : '<span class="sess-active">Active</span>'}</td>
      <td>
        ${!s.ended_at ? `
          <button class="btn-table-action accent" onclick="generateQR(${s.id},'${s.subject}')">QR</button>
          <button class="btn-table-action green"  onclick="viewLive(${s.id},'${s.subject}')">Live</button>
          <button class="btn-table-action danger" onclick="endSession(${s.id})">End</button>
        ` : `<button class="btn-table-action" onclick="viewLive(${s.id},'${s.subject}')">View</button>`}
      </td>
    </tr>
  `).join('');
}

document.getElementById('refreshSessionsBtn').addEventListener('click', loadSessions);

document.getElementById('createSessionBtn').addEventListener('click', async () => {
  const classroom_id = document.getElementById('sessClassroom').value;
  const subject      = document.getElementById('sessSubject').value.trim();
  const msg          = document.getElementById('createSessionMsg');
  if (!classroom_id || !subject) { showMsg(msg,'error','Classroom and Subject required'); return; }
  const data = await apiFetch('/api/faculty/sessions','POST',{ classroom_id:parseInt(classroom_id), subject });
  if (data) {
    showMsg(msg,'success',`✓ Session #${data.session_id} started! Share this ID with students.`);
    document.getElementById('sessSubject').value = '';
    loadSessions();
  }
});

async function endSession(id) {
  if (!confirm(`End session #${id}? Students can no longer mark attendance.`)) return;
  const data = await apiFetch(`/api/faculty/sessions/${id}/end`,'PUT');
  if (data) { loadSessions(); loadDashboard(); }
}

// ── Live Attendance ────────────────────────────────────────────
let liveInterval = null;

async function viewLive(sessionId, subject) {
  document.getElementById('livePanel').style.display = 'block';
  document.getElementById('livePanelTitle').textContent = `${subject} (#${sessionId})`;
  document.getElementById('livePanel').scrollIntoView({ behavior:'smooth' });

  const refreshLive = async () => {
    const rows = await apiFetch(`/api/attendance/session/${sessionId}`);
    if (!rows) return;
    const tbody = document.getElementById('liveBody');
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No attendance yet</td></tr>'; return;
    }
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>${r.student_name}</td>
        <td><code>${r.roll_number}</code></td>
        <td>${badge(r.geo_valid)}</td>
        <td>${badge(r.face_valid)}</td>
        <td>${badge(r.qr_valid)}</td>
        <td>${r.face_similarity ? (r.face_similarity*100).toFixed(1)+'%' : '–'}</td>
        <td>${fmtDate(r.marked_at)}</td>
      </tr>
    `).join('');
  };

  await refreshLive();
  if (liveInterval) clearInterval(liveInterval);
  liveInterval = setInterval(refreshLive, 5000); // auto-refresh every 5s
}

document.getElementById('closeLiveBtn').addEventListener('click', () => {
  document.getElementById('livePanel').style.display = 'none';
  if (liveInterval) { clearInterval(liveInterval); liveInterval = null; }
});

// ── QR Code ────────────────────────────────────────────────────
async function generateQR(sessionId, subject) {
  const data = await apiFetch(`/api/faculty/qr/${sessionId}`, 'POST');
  if (!data) return;
  document.getElementById('qrSessionLabel').textContent = `Session #${sessionId} — ${subject}`;
  document.getElementById('qrImage').src = data.qr_image;
  document.getElementById('qrExpiry').textContent = `Expires: ${fmtDate(data.expires_at)} UTC`;
  document.getElementById('qrModal').classList.remove('hidden');
}
document.getElementById('closeQrModal').addEventListener('click', () => {
  document.getElementById('qrModal').classList.add('hidden');
});

// ── Students (read-only) ───────────────────────────────────────
async function loadStudents() {
  const students = await apiFetch('/api/students/list');
  if (!students) return;
  const tbody = document.getElementById('studentsBody');
  if (!students.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-row">No students yet</td></tr>'; return;
  }
  tbody.innerHTML = students.map(s => `
    <tr>
      <td>${s.id}</td>
      <td>${s.name}</td>
      <td><code>${s.roll_number}</code></td>
      <td>${s.email || '–'}</td>
      <td>${s.face_enrolled
        ? '<span class="face-yes">✓ Enrolled</span>'
        : '<span class="face-no">✗ Not enrolled</span>'}</td>
    </tr>
  `).join('');
}
document.getElementById('refreshStudentsBtn').addEventListener('click', loadStudents);

// ── Timetable ──────────────────────────────────────────────────
async function loadMyTimetable() {
  const records = await apiFetch('/api/timetable/faculty');
  if (!records) return;
  
  const tbody = document.getElementById('timetableBody');
  if (!records.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No assigned timetable slots found for you.</td></tr>';
    return;
  }
  
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  let html = '';
  
  for (const day of days) {
    let rowHtml = `<tr><td style="font-weight:bold;">${day}</td>`;
    for (let period = 1; period <= 6; period++) {
      const slots = records.filter(r => r.day_of_week === day && r.period === period);
      
      if (slots.length === 0) {
        rowHtml += `<td class="empty-slot">–</td>`;
      } else {
        let cellHtml = slots.map(s => {
          let str = `<div style="font-size: 0.9em; font-weight: 500;">${s.subject}</div>`;
          str += `<div style="font-size: 0.8em; color: #a1a1aa;">${s.branch}-${s.sem}-${s.section}</div>`;
          if (s.room) str += `<div style="font-size: 0.8em; color: #a1a1aa;">@ ${s.room}</div>`;
          if (s.batch) str += `<div style="font-size: 0.8em; color: #3b82f6;">(${s.batch})</div>`;
          return `<div style="margin-bottom: 0.4rem; padding: 0.4rem; background: rgba(59, 130, 246, 0.15); border-left: 3px solid #3b82f6; border-radius: 4px;">${str}</div>`;
        }).join('');
        rowHtml += `<td>${cellHtml}</td>`;
      }
    }
    rowHtml += `</tr>`;
    html += rowHtml;
  }
  
  tbody.innerHTML = html;
}

document.getElementById('refreshTimetableBtn').addEventListener('click', loadMyTimetable);

// ── Helpers ────────────────────────────────────────────────────
async function loadClassroomsForSelect(selectId) {
  const classrooms = await apiFetch('/api/faculty/classrooms');
  if (!classrooms) return;
  const sel = document.getElementById(selectId);
  sel.innerHTML = '<option value="">Select classroom…</option>' +
    classrooms.map(c => `<option value="${c.id}">${c.name} (${c.radius_m}m)</option>`).join('');
}

async function apiFetch(url, method='GET', body=null) {
  try {
    const opts = { method, credentials:'include', headers:{} };
    if (body) { opts.headers['Content-Type']='application/json'; opts.body=JSON.stringify(body); }
    const res  = await fetch(url, opts);
    const data = await res.json();
    if (!res.ok) { alert(data.error || `Error ${res.status}`); return null; }
    return data;
  } catch { alert('Network error'); return null; }
}

function showMsg(el, type, text) {
  el.textContent = text; el.className = `msg-box ${type}`;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 7000);
}

function badge(val) {
  return val ? '<span class="badge-pass">✓</span>' : '<span class="badge-fail">✗</span>';
}

function fmtDate(iso) {
  if (!iso) return '–';
  return new Date(iso + (iso.endsWith('Z') ? '' : 'Z')).toLocaleString();
}
