/**
 * admin.js  –  Admin Portal
 * Handles: Dashboard, Faculty, Students, Classrooms, Sessions, Report
 */

// ══════════════════════════════════════════════════════════
// Auth Guard
// ══════════════════════════════════════════════════════════
let userRole = null;
let userBranch = null;

async function checkAuth() {
  const res = await fetch('/api/auth/me', { credentials: 'include' });
  if (!res.ok) {
    window.location.href = '/';
    return;
  }
  const user = await res.json();
  if (user.role !== 'admin' && user.role !== 'branch_admin') {
    window.location.href = '/';
    return;
  }
  userRole = user.role;
  userBranch = user.branch;
  
  if (userRole === 'admin') {
    document.getElementById('navBranchAdmins').style.display = 'flex';
  } else {
    const sBranchInput = document.getElementById('sBranch');
    if (sBranchInput) {
      sBranchInput.value = userBranch;
      sBranchInput.disabled = true;
    }
    document.querySelector('[data-tab="classrooms-tab"]').style.display = 'none';
  }
}
checkAuth();

// ══════════════════════════════════════════════════════════
// Sidebar Navigation
// ══════════════════════════════════════════════════════════
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    item.classList.add('active');
    document.getElementById(item.dataset.tab).classList.add('active');

    const tab = item.dataset.tab;
    if (tab === 'dashboard-tab')  loadDashboard();
    if (tab === 'branch-admins-tab') loadBranchAdmins();
    if (tab === 'faculty-tab')    loadFaculty();
    if (tab === 'students-tab')   loadStudents();
    if (item.dataset.tab === 'classrooms-tab') loadClassrooms();
    if (item.dataset.tab === 'sessions-tab')   { loadSessions(); }
    if (item.dataset.tab === 'report-tab')     loadReport();
    if (item.dataset.tab === 'manage-timetable-tab') {
      loadTimetableAdmin();
      populateFacultyDropdown();
    }
  });
});

// Collapsible toggles
document.querySelectorAll('.toggle-header').forEach(hdr => {
  hdr.addEventListener('click', () => {
    hdr.classList.toggle('open');
    document.getElementById(hdr.dataset.target).classList.toggle('open');
  });
});

// Logout
document.getElementById('logoutBtn').addEventListener('click', async () => {
  await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  window.location.href = '/';
});

// ══════════════════════════════════════════════════════════
// DASHBOARD
// ══════════════════════════════════════════════════════════
async function loadDashboard() {
  const data = await api('/api/admin/dashboard');
  if (!data) return;

  document.getElementById('ds-students').textContent   = data.total_students;
  document.getElementById('ds-faculty').textContent    = data.total_faculty   || 0;
  document.getElementById('ds-active').textContent     = data.active_sessions;
  document.getElementById('ds-attendance').textContent = data.total_attendance;

  const tbody = document.getElementById('recentBody');
  if (!data.recent_attendance.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No records yet</td></tr>';
    return;
  }
  tbody.innerHTML = data.recent_attendance.map(r => `
    <tr>
      <td>${r.name}</td>
      <td><code>${r.roll_number}</code></td>
      <td>${r.subject}</td>
      <td>${r.faculty_name || '—'}</td>
      <td>${badge(r.geo_valid)}</td>
      <td>${badge(r.face_valid)}</td>
      <td>${fmtDate(r.marked_at)}</td>
    </tr>
  `).join('');
}
loadDashboard();

// ══════════════════════════════════════════════════════════
// BRANCH ADMINS
// ══════════════════════════════════════════════════════════
async function loadBranchAdmins() {
  if (userRole !== 'admin') return;
  const rows = await api('/api/admin/branch-admins');
  if (!rows) return;
  const tbody = document.getElementById('branchAdminsBody');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="4" class="empty-row">No branch admins yet</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(b => `
    <tr>
      <td>${b.id}</td>
      <td><code>${b.username}</code></td>
      <td>${b.branch}</td>
      <td>${fmtDate(b.created_at)}</td>
    </tr>
  `).join('');
}

document.getElementById('addBranchAdminBtn')?.addEventListener('click', async () => {
  const username = document.getElementById('baUsername').value.trim();
  const password = document.getElementById('baPassword').value.trim() || 'admin123';
  const branch   = document.getElementById('baBranch').value.trim();
  const msg      = document.getElementById('addBranchAdminMsg');

  if (!username || !branch) { showMsg(msg, 'error', 'Username and Branch required'); return; }

  const data = await api('/api/admin/branch-admins', 'POST', { username, password, branch });
  if (data) {
    showMsg(msg, 'success', `✓ Branch Admin added for ${branch}`);
    loadBranchAdmins();
    ['baUsername','baBranch'].forEach(id => document.getElementById(id).value = '');
  }
});

// ══════════════════════════════════════════════════════════
// FACULTY
// ══════════════════════════════════════════════════════════
async function loadFaculty() {
  const rows = await api('/api/admin/faculty');
  if (!rows) return;
  const tbody = document.getElementById('facultyBody');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-row">No faculty added yet</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(f => `
    <tr>
      <td>${f.id}</td>
      <td>${f.name}</td>
      <td><code>${f.username || '–'}</code></td>
      <td>${f.department || '–'}</td>
      <td>
        <button class="btn-table-action danger" onclick="deleteFaculty(${f.id})">Delete</button>
      </td>
    </tr>
  `).join('');
}

document.getElementById('addFacultyBtn').addEventListener('click', async () => {
  const name     = document.getElementById('fName').value.trim();
  const username = document.getElementById('fUsername').value.trim();
  const email    = document.getElementById('fEmail').value.trim();
  const dept     = document.getElementById('fDept').value.trim();
  const pass     = document.getElementById('fPass').value.trim() || 'faculty123';
  const msg      = document.getElementById('addFacultyMsg');

  if (!name || !username) {
    showMsg(msg, 'error', 'Name and Username are required');
    return;
  }

  const data = await api('/api/admin/faculty', 'POST', {
    name, username, email, department: dept, password: pass
  });

  if (data) {
    showMsg(msg, 'success',
      `✓ Faculty added!  Login: ${data.username} / ${data.password}`);
    loadFaculty();
    ['fName','fUsername','fEmail','fDept'].forEach(id => {
      document.getElementById(id).value = '';
    });
    document.getElementById('fPass').value = 'faculty123';
  }
});

async function deleteFaculty(id) {
  if (!confirm('Delete this faculty member?')) return;
  const data = await api(`/api/admin/faculty/${id}`, 'DELETE');
  if (data) loadFaculty();
}

// ══════════════════════════════════════════════════════════
// STUDENTS
// ══════════════════════════════════════════════════════════
async function loadStudents() {
  const students = await api('/api/students/list');
  if (!students) return;
  const tbody = document.getElementById('studentsBody');
  if (!students.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">No students yet</td></tr>';
    return;
  }
  tbody.innerHTML = students.map(s => `
    <tr>
      <td>${s.id}</td>
      <td>${s.name}</td>
      <td><code>${s.roll_number}</code></td>
      <td>${s.branch || '–'}</td>
      <td>${s.sem || '–'}</td>
      <td>${s.section || '–'}</td>
      <td>${s.face_enrolled
        ? '<span class="face-yes">✓ Enrolled</span>'
        : '<span class="face-no">✗ Not enrolled</span>'}</td>
      <td>
        <button class="btn-table-action danger" onclick="deleteStudent(${s.id})">Delete</button>
      </td>
    </tr>
  `).join('');
}

document.getElementById('refreshStudentsBtn').addEventListener('click', loadStudents);

document.getElementById('addStudentBtn').addEventListener('click', async () => {
  const name  = document.getElementById('sName').value.trim();
  const roll  = document.getElementById('sRoll').value.trim();
  const email = document.getElementById('sEmail').value.trim();
  const branch = userRole === 'branch_admin' ? userBranch : document.getElementById('sBranch').value.trim();
  const sem = parseInt(document.getElementById('sSem').value) || 1;
  const section = document.getElementById('sSection').value.trim();
  const pass  = document.getElementById('sPass').value.trim() || 'pass1234';
  const msg   = document.getElementById('addStudentMsg');

  if (!name || !roll) { showMsg(msg, 'error', 'Name and Roll Number required'); return; }

  const data = await api('/api/students/add', 'POST',
    { name, roll_number: roll, email, branch, sem, section, password: pass });
  if (data) {
    showMsg(msg, 'success',
      `✓ Student added! ID: ${data.student_id}  Login: ${data.username} / ${data.password}`);
    loadStudents();
    const fieldsToClear = ['sName','sRoll','sEmail', 'sSem', 'sSection'];
    if (userRole === 'admin') fieldsToClear.push('sBranch');
    
    fieldsToClear.forEach(id => {
      if (document.getElementById(id)) document.getElementById(id).value = '';
    });
  }
});

async function deleteStudent(id) {
  if (!confirm('Delete this student?')) return;
  const data = await api(`/api/students/${id}`, 'DELETE');
  if (data) loadStudents();
}

// ── Face enrollment camera ─────────────────────────────────
let enrollStream = null;

document.getElementById('startEnrollCamBtn').addEventListener('click', async () => {
  try {
    enrollStream = await navigator.mediaDevices.getUserMedia({ video: true });
    document.getElementById('enrollVideo').srcObject = enrollStream;
    document.getElementById('captureEnrollBtn').disabled = false;
    document.getElementById('startEnrollCamBtn').textContent = '● On';
  } catch {
    showMsg(document.getElementById('enrollMsg'), 'error', 'Cannot access camera');
  }
});

document.getElementById('captureEnrollBtn').addEventListener('click', async () => {
  const studentId = document.getElementById('enrollStudentId').value;
  const msg       = document.getElementById('enrollMsg');
  if (!studentId) { showMsg(msg, 'error', 'Enter Student ID first'); return; }

  const b64  = captureFrame('enrollVideo', 'enrollCanvas');
  const data = await api('/api/students/enroll-face', 'POST',
    { student_id: parseInt(studentId), image: b64 });
  if (data) {
    showMsg(msg, 'success', '✓ Face enrolled successfully!');
    loadStudents();
    if (enrollStream) {
      enrollStream.getTracks().forEach(t => t.stop());
      enrollStream = null;
      document.getElementById('startEnrollCamBtn').textContent = '▶ Start Camera';
      document.getElementById('captureEnrollBtn').disabled = true;
    }
  }
});

// ══════════════════════════════════════════════════════════
// CLASSROOMS
// ══════════════════════════════════════════════════════════
async function loadClassrooms() {
  const rows = await api('/api/admin/classrooms');
  if (!rows) return;
  const tbody = document.getElementById('classroomsBody');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-row">No classrooms yet</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(c => `
    <tr>
      <td>${c.id}</td>
      <td>${c.name}</td>
      <td>${c.latitude.toFixed(6)}</td>
      <td>${c.longitude.toFixed(6)}</td>
      <td>${c.radius_m}m</td>
      <td><button class="btn-table-action danger" onclick="deleteClassroom(${c.id})">Delete</button></td>
    </tr>
  `).join('');
}

document.getElementById('refreshClassroomsBtn').addEventListener('click', loadClassrooms);

document.getElementById('useMyLocationBtn').addEventListener('click', () => {
  if (!navigator.geolocation) { alert('Geolocation not supported'); return; }
  navigator.geolocation.getCurrentPosition(pos => {
    document.getElementById('cLat').value = pos.coords.latitude.toFixed(7);
    document.getElementById('cLon').value = pos.coords.longitude.toFixed(7);
  }, () => alert('Could not get location'));
});

document.getElementById('addClassroomBtn').addEventListener('click', async () => {
  const name      = document.getElementById('cName').value.trim();
  const latitude  = parseFloat(document.getElementById('cLat').value);
  const longitude = parseFloat(document.getElementById('cLon').value);
  const radius_m  = parseFloat(document.getElementById('cRadius').value) || 50;
  const msg       = document.getElementById('addClassroomMsg');

  if (!name || isNaN(latitude) || isNaN(longitude)) {
    showMsg(msg, 'error', 'Name, Latitude and Longitude are required');
    return;
  }
  const data = await api('/api/admin/classrooms', 'POST',
    { name, latitude, longitude, radius_m });
  if (data) {
    showMsg(msg, 'success', `✓ Classroom "${name}" saved (ID: ${data.id})`);
    loadClassrooms();
    ['cName','cLat','cLon'].forEach(id => document.getElementById(id).value = '');
    document.getElementById('cRadius').value = '50';
  }
});

async function deleteClassroom(id) {
  if (!confirm('Delete this classroom?')) return;
  const data = await api(`/api/admin/classrooms/${id}`, 'DELETE');
  if (data) loadClassrooms();
}

// ══════════════════════════════════════════════════════════
// SESSIONS
// ══════════════════════════════════════════════════════════
async function loadSessions() {
  const sessions = await api('/api/admin/sessions');
  if (!sessions) return;
  const tbody = document.getElementById('sessionsBody');
  if (!sessions.length) {
    tbody.innerHTML = '<tr><td colspan="8" class="empty-row">No sessions yet</td></tr>';
    return;
  }
  tbody.innerHTML = sessions.map(s => `
    <tr>
      <td>${s.id}</td>
      <td>${s.subject}</td>
      <td>${s.faculty_name || '—'}</td>
      <td>${s.classroom_name}</td>
      <td>${fmtDate(s.started_at)}</td>
      <td>${s.attendance_count || 0}</td>
      <td>${s.ended_at
        ? '<span class="sess-ended">Ended</span>'
        : '<span class="sess-active">Active</span>'}</td>
      <td>
        ${!s.ended_at
          ? `<button class="btn-table-action accent" onclick="generateQR(${s.id},'${s.subject}')">QR</button>
             <button class="btn-table-action danger" onclick="endSession(${s.id})">End</button>`
          : '–'}
      </td>
    </tr>
  `).join('');
}

document.getElementById('refreshSessionsBtn').addEventListener('click', loadSessions);

async function endSession(id) {
  if (!confirm(`End session ${id}?`)) return;
  const data = await api(`/api/admin/sessions/${id}/end`, 'PUT');
  if (data) loadSessions();
}

async function generateQR(sessionId, subject) {
  const data = await api(`/api/qr/generate/${sessionId}`, 'POST');
  if (!data) return;
  document.getElementById('qrSessionLabel').textContent = `Session ${sessionId} — ${subject}`;
  document.getElementById('qrImage').src   = data.qr_image;
  document.getElementById('qrExpiry').textContent = `Expires: ${fmtDate(data.expires_at)} UTC`;
  document.getElementById('qrModal').classList.remove('hidden');
}
document.getElementById('closeQrModal').addEventListener('click', () => {
  document.getElementById('qrModal').classList.add('hidden');
});

// ══════════════════════════════════════════════════════════
// REPORT
// ══════════════════════════════════════════════════════════
async function loadReport() {
  const records = await api('/api/attendance/report');
  if (!records) return;
  const tbody = document.getElementById('reportBody');
  if (!records.length) {
    tbody.innerHTML = '<tr><td colspan="10" class="empty-row">No attendance records yet</td></tr>';
    return;
  }
  tbody.innerHTML = records.map(r => `
    <tr>
      <td>${r.name}</td>
      <td><code>${r.roll_number}</code></td>
      <td>${r.subject}</td>
      <td>${r.faculty_name || '—'}</td>
      <td>${r.classroom}</td>
      <td>${badge(r.geo_valid)}</td>
      <td>${badge(r.face_valid)}</td>
      <td>${badge(r.qr_valid)}</td>
      <td>${r.face_similarity ? (r.face_similarity*100).toFixed(1)+'%' : '–'}</td>
      <td>${fmtDate(r.marked_at)}</td>
    </tr>
  `).join('');
}
document.getElementById('refreshReportBtn').addEventListener('click', loadReport);

// ══════════════════════════════════════════════════════════
// TIMETABLE MANAGEMENT
// ══════════════════════════════════════════════════════════
async function loadTimetableAdmin() {
  const rows = await api('/api/timetable/manage');
  if (!rows) return;
  const tbody = document.getElementById('timetableAdminBody');
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No timetable slots found</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(t => `
    <tr>
      <td>${t.id}</td>
      <td>${t.branch}-${t.sem}-${t.section}</td>
      <td>${t.day_of_week} / P${t.period}</td>
      <td>${t.subject}</td>
      <td>${t.room || '–'} ${t.batch ? `(${t.batch})` : ''}</td>
      <td>${t.faculty_name || '–'}</td>
      <td><button class="btn-table-action danger" onclick="deleteTimetableSlot(${t.id})">Delete</button></td>
    </tr>
  `).join('');
  
  if (userRole === 'branch_admin') {
    const tBranchInput = document.getElementById('tBranch');
    if (tBranchInput) {
      tBranchInput.value = userBranch;
      tBranchInput.disabled = true;
    }
  }
}

document.getElementById('refreshTimetableBtn').addEventListener('click', loadTimetableAdmin);

async function populateFacultyDropdown() {
  const facSelect = document.getElementById('tFaculty');
  if (!facSelect) return;
  
  const faculty = await api('/api/admin/faculty');
  if (!faculty) return;
  
  facSelect.innerHTML = '<option value="">Select Faculty...</option>' + 
    faculty.map(f => `<option value="${f.id}">${f.name} (${f.department || 'No Dept'})</option>`).join('');
}

document.getElementById('addTimetableSlotBtn').addEventListener('click', async () => {
  const branch = userRole === 'branch_admin' ? userBranch : document.getElementById('tBranch').value.trim();
  const sem = document.getElementById('tSem').value;
  const section = document.getElementById('tSection').value.trim();
  const day = document.getElementById('tDay').value;
  const period = document.getElementById('tPeriod').value;
  const subject = document.getElementById('tSubject').value.trim();
  const room = document.getElementById('tRoom').value.trim();
  const batch = document.getElementById('tBatch').value.trim();
  const faculty_id = document.getElementById('tFaculty').value;
  
  const msg = document.getElementById('addTimetableMsg');

  if (!branch || !sem || !section || !subject || !faculty_id) {
    showMsg(msg, 'error', 'Branch, Sem, Section, Subject, and Faculty are required');
    return;
  }

  const data = await api('/api/timetable/manage', 'POST', { 
    branch, sem, section, day_of_week: day, period, subject, room, batch, faculty_id 
  });
  
  if (data) {
    showMsg(msg, 'success', `✓ Timetable slot added successfully`);
    loadTimetableAdmin();
    ['tSem', 'tSection', 'tSubject', 'tRoom', 'tBatch'].forEach(id => document.getElementById(id).value = '');
    document.getElementById('tPeriod').value = '1';
    document.getElementById('tDay').value = 'Mon';
    document.getElementById('tFaculty').value = '';
    if (userRole === 'admin') document.getElementById('tBranch').value = '';
  }
});

async function deleteTimetableSlot(id) {
  if (!confirm('Delete this timetable slot?')) return;
  const data = await api(`/api/timetable/manage/${id}`, 'DELETE');
  if (data) loadTimetableAdmin();
}

// ══════════════════════════════════════════════════════════
// HELPERS
// ══════════════════════════════════════════════════════════
async function api(url, method = 'GET', body = null) {
  try {
    const opts = { method, credentials: 'include', headers: {} };
    if (body) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res  = await fetch(url, opts);
    const data = await res.json();
    if (!res.ok) { alert(data.error || `Error ${res.status}`); return null; }
    return data;
  } catch (e) { alert('Network error'); return null; }
}

function showMsg(el, type, text) {
  el.textContent = text;
  el.className   = `msg-box ${type}`;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 7000);
}

function badge(val) {
  return val
    ? '<span class="badge-pass">✓</span>'
    : '<span class="badge-fail">✗</span>';
}

function fmtDate(iso) {
  if (!iso) return '–';
  return new Date(iso + (iso.endsWith('Z') ? '' : 'Z')).toLocaleString();
}

function captureFrame(videoId, canvasId) {
  const v = document.getElementById(videoId);
  const c = document.getElementById(canvasId);
  c.width  = v.videoWidth  || 640;
  c.height = v.videoHeight || 480;
  c.getContext('2d').drawImage(v, 0, 0);
  return c.toDataURL('image/jpeg', 0.92);
}
