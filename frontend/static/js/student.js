/**
 * student.js  –  Student Portal Logic
 *
 * Flow:
 *   1. Load session info
 *   2. Capture GPS → geo-fence validation (result stored locally)
 *   3. Capture face image via webcam (stored locally)
 *   4. (Optional) scan QR code
 *   5. Submit all factors to /api/attendance/mark
 */

// ═══════════════════════════════════════════════════════════════
// Auth Guard + User Info
// ═══════════════════════════════════════════════════════════════
let currentUser = null;

async function checkAuth() {
  const res  = await fetch('/api/auth/me', { credentials: 'include' });
  const data = await res.json();
  if (!res.ok || data.role !== 'student') {
    window.location.href = '/';
    return;
  }
  currentUser = data;
  const initial = (data.username || '?')[0].toUpperCase();
  document.getElementById('userInitial').textContent  = initial;
  document.getElementById('sidebarName').textContent  = data.username;
}
checkAuth();

// ═══════════════════════════════════════════════════════════════
// Sidebar Navigation
// ═══════════════════════════════════════════════════════════════
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    item.classList.add('active');
    document.getElementById(item.dataset.tab).classList.add('active');
    if (item.dataset.tab === 'mark-tab') fetchActiveSessions();
    if (item.dataset.tab === 'records-tab') loadMyRecords();
    if (item.dataset.tab === 'timetable-tab') loadMyTimetable();
  });
});

document.getElementById('logoutBtn').addEventListener('click', async () => {
  await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  window.location.href = '/';
});

// ═══════════════════════════════════════════════════════════════
// State
// ═══════════════════════════════════════════════════════════════
let sessionData   = null;   // loaded session info
let capturedFaceB64 = null; // base64 JPEG from webcam
let geoResult     = null;   // { latitude, longitude, valid }
let qrPayloadText = null;   // raw scanned QR text (optional)
let webcamStream  = null;   // MediaStream
let qrScanner     = null;   // Html5Qrcode instance

// ═══════════════════════════════════════════════════════════════
// STEP 1 – Active Sessions
// ═══════════════════════════════════════════════════════════════
async function fetchActiveSessions() {
  const container = document.getElementById('activeSessionsContainer');
  container.innerHTML = '<div class="check-result check-info">Checking for active classes...</div>';
  document.getElementById('sessionInfo').classList.add('hidden');
  sessionData = null;

  const sessions = await apiFetch('/api/attendance/active_sessions');
  if (!sessions) return;

  if (!sessions.length) {
    container.innerHTML = '<div class="check-result check-fail">No active classes found for your subjects right now.</div>';
    return;
  }

  container.innerHTML = sessions.map(s => `
    <div class="active-session-card" style="cursor:pointer; margin-bottom: 0.5rem; padding: 1rem; border: 1px solid #334155; border-radius: 8px; background: rgba(255,255,255,0.02);" onclick='selectSession(${JSON.stringify(s)})'>
      <div style="font-weight: 600; font-size: 1.1rem; margin-bottom: 0.2rem;">${s.subject}</div>
      <div style="font-size: 0.9rem; color: #94a3b8;">${s.faculty_name || 'Faculty'} • @ ${s.classroom_name}</div>
    </div>
  `).join('');
}

// Call on initial load if mark-tab is active
if (document.getElementById('mark-tab').classList.contains('active')) {
  fetchActiveSessions();
}

window.selectSession = function(data) {
  sessionData = data;
  const container = document.getElementById('activeSessionsContainer');
  container.innerHTML = `<div class="check-result check-pass">✓ Selected: ${data.subject}</div>`;
  
  const info  = document.getElementById('sessionInfo');
  info.classList.remove('hidden');
  info.innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:0.5rem;">
      <div><span class="si-label">Subject</span><div class="si-val">${data.subject}</div></div>
      <div><span class="si-label">Classroom</span><div class="si-val">${data.classroom_name}</div></div>
      <div><span class="si-label">Geo-fence Radius</span><div class="si-val">${data.radius_m}m</div></div>
      <div><span class="si-label">Session ID</span><div class="si-val">#${data.id}</div></div>
    </div>
    <button class="btn-sm" style="margin-top: 1rem;" onclick="fetchActiveSessions()">Change Class</button>
  `;
}

// ═══════════════════════════════════════════════════════════════
// STEP 2 – Geo-Fence
// ═══════════════════════════════════════════════════════════════
document.getElementById('getLocationBtn').addEventListener('click', getLocation);

function getLocation() {
  if (!sessionData) { alert('Please load a session first (Step 1)'); return; }
  if (!navigator.geolocation) { setGeoStatus('fail', 'Geolocation not supported by this browser'); return; }

  setGeoStatus('loading', 'Acquiring GPS…');
  document.getElementById('geoCoords').textContent = 'Fetching…';

  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const { latitude, longitude, accuracy } = pos.coords;
      document.getElementById('geoCoords').textContent =
        `${latitude.toFixed(6)}, ${longitude.toFixed(6)}`;

      // Client-side distance estimate (informational only; server re-validates)
      const dist = haversine(latitude, longitude, sessionData.latitude, sessionData.longitude);
      const inside = dist <= sessionData.radius_m;
      document.getElementById('geoDistance').textContent =
        `~${dist.toFixed(1)}m from classroom (limit: ${sessionData.radius_m}m) | GPS accuracy: ±${accuracy.toFixed(0)}m`;

      if (inside) {
        setGeoStatus('success', '✓ Inside geo-fence');
        setCheckResult('geoResult', 'pass', `Inside classroom boundary (${dist.toFixed(1)}m away)`);
      } else {
        setGeoStatus('fail', '✗ Outside geo-fence');
        setCheckResult('geoResult', 'fail', `You appear to be ${dist.toFixed(1)}m away – attendance requires you to be within ${sessionData.radius_m}m`);
      }

      geoResult = { latitude, longitude, valid: inside };
    },
    (err) => {
      const msgs = { 1: 'Location permission denied', 2: 'Location unavailable', 3: 'Location request timed out' };
      setGeoStatus('fail', msgs[err.code] || 'Location error');
      setCheckResult('geoResult', 'fail', msgs[err.code] || 'Could not get location');
    },
    { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 }
  );
}

function setGeoStatus(cls, text) {
  const el = document.getElementById('geoStatus');
  el.className = `geo-status ${cls}`;
  el.textContent = text;
}

// ═══════════════════════════════════════════════════════════════
// STEP 3 – Webcam Face Capture
// ═══════════════════════════════════════════════════════════════
document.getElementById('startCameraBtn').addEventListener('click', startCamera);
document.getElementById('captureFaceBtn').addEventListener('click', captureFace);

async function startCamera() {
  try {
    webcamStream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }
    });
    const video = document.getElementById('webcamVideo');
    video.srcObject = webcamStream;
    document.getElementById('captureFaceBtn').disabled = false;
    document.getElementById('startCameraBtn').textContent = '● Camera On';
    setCheckResult('faceResult', 'info', 'Camera ready – position your face inside the oval guide');
  } catch (err) {
    setCheckResult('faceResult', 'fail', 'Camera access denied or unavailable');
  }
}

function captureFace() {
  const video  = document.getElementById('webcamVideo');
  const canvas = document.getElementById('faceCanvas');
  canvas.width  = video.videoWidth  || 640;
  canvas.height = video.videoHeight || 480;
  canvas.getContext('2d').drawImage(video, 0, 0);
  capturedFaceB64 = canvas.toDataURL('image/jpeg', 0.92);

  // Show thumbnail preview
  document.getElementById('capturedFaceImg').src = capturedFaceB64;
  document.getElementById('capturedFacePreview').classList.remove('hidden');
  setCheckResult('faceResult', 'pass', '✓ Face captured – will be verified on submit');

  // Stop camera after capture to save resources
  if (webcamStream) { webcamStream.getTracks().forEach(t => t.stop()); webcamStream = null; }
  document.getElementById('captureFaceBtn').disabled = true;
  document.getElementById('startCameraBtn').textContent = 'Retake';
  // Allow retake
  document.getElementById('startCameraBtn').onclick = async () => {
    capturedFaceB64 = null;
    document.getElementById('capturedFacePreview').classList.add('hidden');
    document.getElementById('captureFaceBtn').disabled = false;
    document.getElementById('startCameraBtn').textContent = 'Camera On';
    document.getElementById('startCameraBtn').onclick = startCamera;
    await startCamera();
  };
}

// ═══════════════════════════════════════════════════════════════
// STEP 4 – QR Scanner (Optional)
// ═══════════════════════════════════════════════════════════════
document.getElementById('startQrBtn').addEventListener('click', toggleQrScanner);

async function toggleQrScanner() {
  const readerDiv = document.getElementById('qrReader');
  const btn       = document.getElementById('startQrBtn');

  if (qrScanner) {
    // Stop scanner
    await qrScanner.stop();
    qrScanner = null;
    readerDiv.style.display = 'none';
    btn.textContent = 'Start QR Scanner';
    return;
  }

  readerDiv.style.display = 'block';
  btn.textContent = 'Stop Scanner';

  qrScanner = new Html5Qrcode('qrReader');
  try {
    await qrScanner.start(
      { facingMode: 'environment' },
      { fps: 10, qrbox: { width: 250, height: 250 } },
      (text) => {
        qrPayloadText = text;
        setCheckResult('qrResult', 'pass', '✓ QR code scanned');
        document.getElementById('qrPayload').textContent = `Payload: ${text}`;
        document.getElementById('qrPayload').classList.remove('hidden');
        // Auto-stop
        qrScanner.stop().then(() => {
          qrScanner = null;
          readerDiv.style.display = 'none';
          btn.textContent = 'Rescan QR';
        });
      },
      () => {} // silent per-frame errors
    );
  } catch (err) {
    setCheckResult('qrResult', 'fail', 'Camera access denied for QR scanner');
    readerDiv.style.display = 'none';
    btn.textContent = 'Start QR Scanner';
    qrScanner = null;
  }
}

// ═══════════════════════════════════════════════════════════════
// SUBMIT – Mark Attendance
// ═══════════════════════════════════════════════════════════════
document.getElementById('markAttendanceBtn').addEventListener('click', markAttendance);

async function markAttendance() {
  const resultBox = document.getElementById('submitResult');
  resultBox.className = 'submit-result hidden';
  resultBox.textContent = '';

  // ── Pre-flight checks ──────────────────────────────────────────
  if (!sessionData) {
    showResult('error', '⚠ Load a session first (Step 1)'); return;
  }
  if (!geoResult) {
    showResult('error', '⚠ Get your location first (Step 2)'); return;
  }
  if (!capturedFaceB64) {
    showResult('error', '⚠ Capture your face first (Step 3)'); return;
  }
  if (!currentUser) {
    showResult('error', '⚠ Not authenticated – please log in again'); return;
  }

  const btn = document.getElementById('markAttendanceBtn');
  btn.disabled = true;
  btn.querySelector('svg').style.animation = 'spin 1s linear infinite';

  const body = {
    session_id:  sessionData.id,
    student_id:  currentUser.ref_id,
    latitude:    geoResult.latitude,
    longitude:   geoResult.longitude,
    face_image:  capturedFaceB64,
    qr_payload:  qrPayloadText || null
  };

  try {
    const res  = await fetch('/api/attendance/mark', {
      method:      'POST',
      credentials: 'include',
      headers:     { 'Content-Type': 'application/json' },
      body:        JSON.stringify(body)
    });
    const data = await res.json();

    if (data.success && data.attendance_marked) {
      const c = data.checks;
      showResult('success', `
        ✅ <strong>Attendance marked successfully!</strong><br><br>
        📍 Geo-fence:   ${c.geo.valid  ? '✓ Pass' : '✗ Fail'} — ${c.geo.distance}m from classroom<br>
        👤 Face match:  ${c.face.valid ? '✓ Pass' : '✗ Fail'} — similarity ${(c.face.similarity*100).toFixed(1)}%<br>
        📱 QR code:     ${c.qr.valid   ? '✓ Valid' : '– ' + c.qr.reason}
      `);
    } else {
      const c = data.checks || {};
      showResult('error', `
        ❌ <strong>Attendance NOT marked</strong><br><br>
        ${data.reason || 'Verification failed'}<br><br>
        📍 Geo-fence:  ${c.geo  ? (c.geo.valid  ? '✓ Pass' : `✗ Fail (${c.geo.distance}m away, limit ${c.geo.radius}m)`) : '–'}<br>
        👤 Face match: ${c.face ? (c.face.valid ? `✓ Pass (${(c.face.similarity*100).toFixed(1)}%)` : `✗ Fail — ${c.face.error || ('sim '+c.face.similarity)}`) : '–'}
      `);
    }
  } catch (err) {
    showResult('error', 'Network error – please check your connection');
  } finally {
    btn.disabled = false;
    btn.querySelector('svg').style.animation = '';
  }
}

function showResult(type, html) {
  const box = document.getElementById('submitResult');
  box.className = `submit-result ${type}`;
  box.innerHTML = html;
  box.classList.remove('hidden');
  box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ═══════════════════════════════════════════════════════════════
// My Records
// ═══════════════════════════════════════════════════════════════
async function loadMyRecords() {
  const records = await apiFetch('/api/attendance/my');
  if (!records) return;

  const tbody = document.getElementById('recordsBody');
  document.getElementById('totalClasses').textContent  = records.length;
  document.getElementById('presentCount').textContent  = records.length;
  document.getElementById('attendancePct').textContent =
    records.length ? '100%' : '–';

  if (!records.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No attendance records yet</td></tr>';
    return;
  }
  tbody.innerHTML = records.map(r => `
    <tr>
      <td>${r.subject}</td>
      <td>${r.classroom_name}</td>
      <td>${fmtDate(r.marked_at)}</td>
      <td>${badge(r.geo_valid)}</td>
      <td>${badge(r.face_valid)}</td>
      <td>${badge(r.qr_valid)}</td>
      <td>${r.face_similarity ? (r.face_similarity * 100).toFixed(1) + '%' : '–'}</td>
    </tr>
  `).join('');
}

document.getElementById('refreshRecordsBtn').addEventListener('click', loadMyRecords);

// ═══════════════════════════════════════════════════════════════
// Timetable
// ═══════════════════════════════════════════════════════════════
async function loadMyTimetable() {
  const records = await apiFetch('/api/timetable/student');
  if (!records) return;
  
  const tbody = document.getElementById('timetableBody');
  if (!records.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No timetable available for your branch/sem/section</td></tr>';
    return;
  }
  
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'];
  let html = '';
  
  for (const day of days) {
    let rowHtml = `<tr><td style="font-weight:bold;">${day}</td>`;
    for (let period = 1; period <= 6; period++) {
      // Find slots for this day and period
      const slots = records.filter(r => r.day_of_week === day && r.period === period);
      
      if (slots.length === 0) {
        rowHtml += `<td class="empty-slot">–</td>`;
      } else {
        // Render slots (might be multiple batches for the same period)
        let cellHtml = slots.map(s => {
          let str = `<div style="font-size: 0.9em; font-weight: 500;">${s.subject}</div>`;
          if (s.room) str += `<div style="font-size: 0.8em; color: #a1a1aa;">@ ${s.room}</div>`;
          if (s.batch) str += `<div style="font-size: 0.8em; color: #3b82f6;">(${s.batch})</div>`;
          return `<div style="margin-bottom: 0.4rem; padding: 0.2rem; background: rgba(255,255,255,0.05); border-radius: 4px;">${str}</div>`;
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

// ═══════════════════════════════════════════════════════════════
// Helpers
// ═══════════════════════════════════════════════════════════════

async function apiFetch(url) {
  try {
    const res  = await fetch(url, { credentials: 'include' });
    const data = await res.json();
    if (!res.ok) { alert(data.error || `Error ${res.status}`); return null; }
    return data;
  } catch { alert('Network error'); return null; }
}

function setCheckResult(id, type, text) {
  const el = document.getElementById(id);
  el.className = `check-result check-${type}`;
  el.textContent = text;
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

/** Haversine distance in metres (client-side preview only). */
function haversine(lat1, lon1, lat2, lon2) {
  const R = 6371000;
  const f1 = lat1 * Math.PI / 180, f2 = lat2 * Math.PI / 180;
  const df = (lat2 - lat1) * Math.PI / 180;
  const dl = (lon2 - lon1) * Math.PI / 180;
  const a  = Math.sin(df/2)**2 + Math.cos(f1)*Math.cos(f2)*Math.sin(dl/2)**2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
}
