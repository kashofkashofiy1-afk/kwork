/* ============================================
   FREELANCE PLATFORM — MAIN.JS
   Global utilities, shared functionality
   ============================================ */

"use strict";

// ── Storage helpers ──
const Storage = {
  get: (key, fallback = null) => {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback; }
    catch { return fallback; }
  },
  set: (key, val) => {
    try { localStorage.setItem(key, JSON.stringify(val)); return true; }
    catch { return false; }
  },
  remove: (key) => localStorage.removeItem(key)
};

// ── Mock auth state ──
const Auth = {
  currentUser: () => Storage.get('fp_user', null),
  login: (user) => { Storage.set('fp_user', user); },
  logout: () => {
    Storage.remove('fp_user');
    window.location.href = getRootPath() + 'login.html';
  },
  isLoggedIn: () => !!Storage.get('fp_user'),
  hasRole: (role) => Storage.get('fp_user')?.role === role
};

// ── Get root path ──
function getRootPath() {
  const depth = window.location.pathname.split('/').filter(Boolean).length;
  const isFile = window.location.pathname.endsWith('.html');
  const levels = isFile ? depth - 1 : depth;
  return levels <= 1 ? './' : '../'.repeat(levels - 1);
}

// ── Toast Notifications ──
const Toast = {
  container: null,
  init() {
    if (this.container) return;
    this.container = document.createElement('div');
    this.container.id = 'toast-container';
    this.container.style.cssText = `
      position:fixed; bottom:24px; right:24px;
      display:flex; flex-direction:column; gap:12px;
      z-index:9999; pointer-events:none;
    `;
    document.body.appendChild(this.container);
  },
  show(message, type = 'info', duration = 3500) {
    this.init();
    const icons = { info:'ℹ️', success:'✅', warning:'⚠️', error:'❌' };
    const colors = {
      info: 'var(--brand-primary)', success: 'var(--brand-green)',
      warning: 'var(--brand-yellow)', error: 'var(--brand-accent)'
    };
    const el = document.createElement('div');
    el.style.cssText = `
      display:flex; align-items:center; gap:12px;
      background:var(--bg-card);
      border:1px solid var(--border);
      border-left:3px solid ${colors[type]};
      border-radius:12px;
      padding:14px 18px;
      box-shadow:var(--shadow-xl);
      font-family:var(--font-body);
      font-size:14px;
      color:var(--text-primary);
      pointer-events:all;
      min-width:280px; max-width:380px;
      transform:translateX(120%);
      transition:transform 0.35s cubic-bezier(.34,1.56,.64,1);
    `;
    el.innerHTML = `<span style="font-size:16px">${icons[type]}</span><span style="flex:1">${message}</span>`;
    this.container.appendChild(el);
    requestAnimationFrame(() => { el.style.transform = 'translateX(0)'; });
    setTimeout(() => {
      el.style.transform = 'translateX(120%)';
      setTimeout(() => el.remove(), 400);
    }, duration);
  },
  success: (msg) => Toast.show(msg, 'success'),
  error:   (msg) => Toast.show(msg, 'error'),
  warning: (msg) => Toast.show(msg, 'warning'),
  info:    (msg) => Toast.show(msg, 'info')
};

// ── Dropdown toggle ──
function initDropdowns() {
  document.querySelectorAll('[data-dropdown]').forEach(trigger => {
    const target = document.getElementById(trigger.dataset.dropdown);
    if (!target) return;
    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      const isOpen = target.classList.contains('open');
      document.querySelectorAll('.dropdown-menu.open').forEach(m => m.classList.remove('open'));
      if (!isOpen) target.classList.add('open');
    });
  });
  document.addEventListener('click', () => {
    document.querySelectorAll('.dropdown-menu.open').forEach(m => m.classList.remove('open'));
  });
}

// ── Modal ──
function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add('open');
}
function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove('open');
}
function initModals() {
  document.querySelectorAll('[data-modal-open]').forEach(btn => {
    btn.addEventListener('click', () => openModal(btn.dataset.modalOpen));
  });
  document.querySelectorAll('[data-modal-close]').forEach(btn => {
    btn.addEventListener('click', () => closeModal(btn.dataset.modalClose));
  });
  document.querySelectorAll('.modal-backdrop').forEach(backdrop => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('open');
    });
  });
}

// ── Tabs ──
function initTabs() {
  document.querySelectorAll('[data-tab-group]').forEach(group => {
    const name = group.dataset.tabGroup;
    group.querySelectorAll('[data-tab]').forEach(btn => {
      btn.addEventListener('click', () => {
        group.querySelectorAll('[data-tab]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const target = btn.dataset.tab;
        document.querySelectorAll(`[data-tab-content="${name}"]`).forEach(c => {
          c.style.display = c.dataset.tabTarget === target ? '' : 'none';
        });
      });
    });
  });
}

// ── Tag Input ──
function initTagInputs() {
  document.querySelectorAll('.tag-input-wrapper').forEach(wrapper => {
    const input = wrapper.querySelector('.tag-text-input');
    if (!input) return;
    input.addEventListener('keydown', (e) => {
      if ((e.key === 'Enter' || e.key === ',') && input.value.trim()) {
        e.preventDefault();
        addTag(wrapper, input.value.trim());
        input.value = '';
      }
      if (e.key === 'Backspace' && !input.value) {
        const tags = wrapper.querySelectorAll('.tag-item');
        if (tags.length) tags[tags.length - 1].remove();
      }
    });
    wrapper.addEventListener('click', () => input.focus());
  });
}

function addTag(wrapper, text) {
  const tag = document.createElement('div');
  tag.className = 'tag-item';
  tag.innerHTML = `<span>${text}</span><span class="tag-remove" onclick="this.parentElement.remove()">✕</span>`;
  wrapper.insertBefore(tag, wrapper.querySelector('.tag-text-input'));
}

// ── Number formatter ──
function formatCurrency(n, currency = '$') {
  return currency + n.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
}

function formatNumber(n) {
  if (n >= 1000000) return (n/1000000).toFixed(1) + 'M';
  if (n >= 1000) return (n/1000).toFixed(1) + 'K';
  return n.toString();
}

function timeAgo(dateStr) {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  if (days < 7) return `${days}d ago`;
  return new Date(dateStr).toLocaleDateString();
}

// ── Stars render ──
function renderStars(rating, max = 5) {
  let html = '<div class="stars">';
  for (let i = 1; i <= max; i++) {
    html += `<span class="star${i > rating ? ' empty' : ''}">★</span>`;
  }
  html += '</div>';
  return html;
}

// ── Animated counter ──
function animateCounter(el, target, duration = 1200) {
  const start = 0;
  const startTime = performance.now();
  function update(now) {
    const elapsed = now - startTime;
    const progress = Math.min(elapsed / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(start + (target - start) * eased).toLocaleString();
    if (progress < 1) requestAnimationFrame(update);
  }
  requestAnimationFrame(update);
}

// ── Intersection observer for animations ──
function initScrollAnimations() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.animate-on-scroll').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(24px)';
    el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
    observer.observe(el);
  });
}

// ── Smooth scroll ──
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) { e.preventDefault(); target.scrollIntoView({ behavior: 'smooth' }); }
  });
});

// ── Init all on DOM ready ──
document.addEventListener('DOMContentLoaded', () => {
  initDropdowns();
  initModals();
  initTabs();
  initTagInputs();
  initScrollAnimations();
  
  // Counter animations
  document.querySelectorAll('[data-counter]').forEach(el => {
    const val = parseInt(el.dataset.counter);
    animateCounter(el, val);
  });
});

// Export globals
window.Toast    = Toast;
window.Auth     = Auth;
window.Storage  = Storage;
window.openModal  = openModal;
window.closeModal = closeModal;
window.formatCurrency = formatCurrency;
window.renderStars    = renderStars;
window.timeAgo        = timeAgo;
