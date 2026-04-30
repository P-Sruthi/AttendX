const form = document.getElementById('loginForm');
const loginBtn = document.getElementById('loginBtn');
const errBox   = document.getElementById('loginError');

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  errBox.classList.add('hidden');
  loginBtn.disabled = true;
  loginBtn.querySelector('.btn-text').textContent = 'Signing in…';

  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value.trim();

  try {
    const res  = await fetch('/api/auth/login', {
      method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    if (!res.ok) { showError(data.error || 'Login failed'); return; }

    // Redirect based on role
    const routes = { admin: '/admin', branch_admin: '/admin', faculty: '/faculty', student: '/student' };
    window.location.href = routes[data.role] || '/';
  } catch {
    showError('Network error — is the server running?');
  } finally {
    loginBtn.disabled = false;
    loginBtn.querySelector('.btn-text').textContent = 'Sign In';
  }
});

function showError(msg) {
  errBox.textContent = msg;
  errBox.classList.remove('hidden');
}
