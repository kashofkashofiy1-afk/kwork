/* ============================================
   FREELANCE PLATFORM — AUTH.JS
   Login & Register page logic
   ============================================ */

"use strict";

// ── Demo accounts ──
const DEMO_ACCOUNTS = [
  { email: 'client@demo.com', password: 'demo123', role: 'client', name: 'Alex Johnson', avatar: 'AJ' },
  { email: 'freelancer@demo.com', password: 'demo123', role: 'freelancer', name: 'Sara Kim', avatar: 'SK' },
  { email: 'admin@demo.com', password: 'demo123', role: 'admin', name: 'Admin User', avatar: 'AU' },
];

function handleLogin(e) {
  e.preventDefault();
  const email    = document.getElementById('email').value.trim();
  const password = document.getElementById('password').value;
  const btn      = document.getElementById('login-btn');

  clearErrors();
  let valid = true;

  if (!email || !email.includes('@')) { showError('email', 'Enter a valid email'); valid = false; }
  if (!password || password.length < 6) { showError('password', 'Password must be at least 6 characters'); valid = false; }
  if (!valid) return;

  btn.textContent = 'Signing in…';
  btn.disabled = true;

  setTimeout(() => {
    const user = DEMO_ACCOUNTS.find(a => a.email === email && a.password === password);
    if (user) {
      Auth.login(user);
      Toast.success(`Welcome back, ${user.name}!`);
      setTimeout(() => {
        const dest = { client: '../client/dashboard.html', freelancer: '../freelancer/dashboard.html', admin: '../admin/dashboard.html' };
        window.location.href = dest[user.role] || '../index.html';
      }, 800);
    } else {
      btn.textContent = 'Sign In';
      btn.disabled = false;
      showError('password', 'Invalid email or password');
      Toast.error('Login failed. Check your credentials.');
    }
  }, 1000);
}

function handleRegister(e) {
  e.preventDefault();
  const name     = document.getElementById('name').value.trim();
  const email    = document.getElementById('email').value.trim();
  const password = document.getElementById('password').value;
  const confirm  = document.getElementById('confirm-password').value;
  const role     = document.querySelector('input[name="role"]:checked')?.value;
  const terms    = document.getElementById('terms')?.checked;
  const btn      = document.getElementById('register-btn');

  clearErrors();
  let valid = true;

  if (!name || name.length < 2)  { showError('name', 'Enter your full name'); valid = false; }
  if (!email || !email.includes('@')) { showError('email', 'Enter a valid email'); valid = false; }
  if (!password || password.length < 8) { showError('password', 'Password must be at least 8 characters'); valid = false; }
  if (password !== confirm) { showError('confirm-password', 'Passwords do not match'); valid = false; }
  if (!terms) { Toast.warning('Please accept the terms and conditions'); valid = false; }
  if (!valid) return;

  btn.textContent = 'Creating account…';
  btn.disabled = true;

  setTimeout(() => {
    const newUser = { email, role: role || 'client', name, avatar: name.split(' ').map(n=>n[0]).join('').toUpperCase().slice(0,2) };
    Auth.login(newUser);
    Toast.success('Account created successfully!');
    setTimeout(() => {
      const dest = { client: '../client/dashboard.html', freelancer: '../freelancer/dashboard.html' };
      window.location.href = dest[newUser.role] || '../index.html';
    }, 800);
  }, 1200);
}

function showError(fieldId, msg) {
  const field = document.getElementById(fieldId);
  if (!field) return;
  field.style.borderColor = 'var(--brand-accent)';
  const err = document.createElement('div');
  err.className = 'form-error err-msg';
  err.textContent = msg;
  field.parentElement.appendChild(err);
}

function clearErrors() {
  document.querySelectorAll('.err-msg').forEach(e => e.remove());
  document.querySelectorAll('.form-input, .form-select').forEach(f => f.style.borderColor = '');
}

// ── Password toggle ──
function initPasswordToggle() {
  document.querySelectorAll('.toggle-password').forEach(btn => {
    btn.addEventListener('click', () => {
      const input = document.getElementById(btn.dataset.target);
      if (!input) return;
      input.type = input.type === 'password' ? 'text' : 'password';
      btn.textContent = input.type === 'password' ? '👁' : '🙈';
    });
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initPasswordToggle();
  document.getElementById('login-form')?.addEventListener('submit', handleLogin);
  document.getElementById('register-form')?.addEventListener('submit', handleRegister);

  // Fill demo credentials on click
  document.querySelectorAll('[data-demo]').forEach(btn => {
    btn.addEventListener('click', () => {
      const acc = DEMO_ACCOUNTS.find(a => a.role === btn.dataset.demo);
      if (!acc) return;
      const emailEl = document.getElementById('email');
      const passEl  = document.getElementById('password');
      if (emailEl) emailEl.value = acc.email;
      if (passEl)  passEl.value  = acc.password;
      Toast.info(`Demo credentials filled for ${acc.role}`);
    });
  });
});
