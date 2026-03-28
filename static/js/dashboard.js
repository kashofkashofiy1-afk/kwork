/* ============================================
   FREELANCE PLATFORM — DASHBOARD.JS
   Dashboard page logic & charts
   ============================================ */

"use strict";

// ── Mock Data ──
const MOCK_ORDERS = [
  { id: 'ORD-0042', title: 'E-commerce Website Development', client: 'Alex Johnson', freelancer: 'Sara Kim', status: 'active', amount: 1200, deadline: '2025-04-10', progress: 60, category: 'Web Dev' },
  { id: 'ORD-0041', title: 'Logo & Brand Identity Package', client: 'Marco Rossi', freelancer: 'James Lee', status: 'pending', amount: 350, deadline: '2025-04-05', progress: 0, category: 'Design' },
  { id: 'ORD-0040', title: 'SEO Optimization Campaign', client: 'Emma Davis', freelancer: 'Priya Patel', status: 'completed', amount: 600, deadline: '2025-03-25', progress: 100, category: 'Marketing' },
  { id: 'ORD-0039', title: 'Mobile App UI/UX Design', client: 'Chris Liu', freelancer: 'Ana Torres', status: 'active', amount: 950, deadline: '2025-04-20', progress: 35, category: 'UI/UX' },
  { id: 'ORD-0038', title: 'Content Writing (10 Articles)', client: 'Rachel Green', freelancer: 'David Wang', status: 'revision', amount: 280, deadline: '2025-04-01', progress: 80, category: 'Writing' },
];

const MOCK_SERVICES = [
  { id: 1, title: 'I will design a professional logo and complete brand identity', seller: 'Sara Kim', level: 'Top Rated', rating: 4.9, reviews: 248, price: 150, category: 'Design', emoji: '🎨', gradient: 'linear-gradient(135deg,#e8e8ff,#ffe8f4)', tags: ['logo','branding','identity'] },
  { id: 2, title: 'I will build a full-stack web application with React and Node.js', seller: 'James Dev', level: 'Level 2', rating: 4.8, reviews: 182, price: 500, category: 'Web Dev', emoji: '💻', gradient: 'linear-gradient(135deg,#e8f4ff,#e8ffe8)', tags: ['react','nodejs','fullstack'] },
  { id: 3, title: 'I will create a stunning mobile app UI/UX design in Figma', seller: 'Ana Torres', level: 'Top Rated', rating: 5.0, reviews: 95, price: 300, category: 'UI/UX', emoji: '📱', gradient: 'linear-gradient(135deg,#fff8e8,#ffe8e8)', tags: ['figma','mobile','ux'] },
  { id: 4, title: 'I will write SEO-optimized blog posts and web content', seller: 'David Wang', level: 'Level 1', rating: 4.7, reviews: 67, price: 80, category: 'Writing', emoji: '✍️', gradient: 'linear-gradient(135deg,#e8fff4,#f4e8ff)', tags: ['seo','writing','content'] },
  { id: 5, title: 'I will set up and manage your Google Ads campaigns', seller: 'Priya Patel', level: 'Level 2', rating: 4.9, reviews: 134, price: 250, category: 'Marketing', emoji: '📈', gradient: 'linear-gradient(135deg,#fff0e8,#e8f0ff)', tags: ['google-ads','ppc','marketing'] },
  { id: 6, title: 'I will develop a custom WordPress website with premium plugins', seller: 'Mike Chen', level: 'Level 2', rating: 4.6, reviews: 211, price: 400, category: 'Web Dev', emoji: '🌐', gradient: 'linear-gradient(135deg,#e8f8ff,#ffe8ff)', tags: ['wordpress','web','cms'] },
];

const MOCK_USERS = [
  { id: 1, name: 'Alex Johnson', email: 'alex@email.com', role: 'client', joined: '2024-01-15', orders: 8, spent: 3200, status: 'active', avatar: 'AJ' },
  { id: 2, name: 'Sara Kim', email: 'sara@email.com', role: 'freelancer', joined: '2023-11-20', orders: 42, earned: 12800, status: 'active', avatar: 'SK' },
  { id: 3, name: 'James Lee', email: 'james@email.com', role: 'freelancer', joined: '2024-02-08', orders: 18, earned: 5600, status: 'active', avatar: 'JL' },
  { id: 4, name: 'Emma Davis', email: 'emma@email.com', role: 'client', joined: '2024-03-01', orders: 3, spent: 950, status: 'active', avatar: 'ED' },
  { id: 5, name: 'Marco Rossi', email: 'marco@email.com', role: 'client', joined: '2023-12-10', orders: 12, spent: 7400, status: 'suspended', avatar: 'MR' },
  { id: 6, name: 'Priya Patel', email: 'priya@email.com', role: 'freelancer', joined: '2024-01-25', orders: 29, earned: 8900, status: 'active', avatar: 'PP' },
];

// ── Status Badge HTML ──
function statusBadge(status) {
  const map = {
    active:    ['badge-primary', 'Active'],
    pending:   ['badge-warning', 'Pending'],
    completed: ['badge-success', 'Completed'],
    revision:  ['badge-teal', 'In Revision'],
    cancelled: ['badge-danger', 'Cancelled'],
    suspended: ['badge-danger', 'Suspended'],
    inactive:  ['badge-neutral', 'Inactive'],
  };
  const [cls, label] = map[status] || ['badge-neutral', status];
  return `<span class="badge ${cls}">${label}</span>`;
}

// ── Render Service Card ──
function renderServiceCard(svc) {
  return `
    <div class="service-card" onclick="location.href='${getRootPath()}service-details.html?id=${svc.id}'">
      <div class="service-card-img-placeholder" style="background:${svc.gradient}">${svc.emoji}</div>
      <div class="service-card-body">
        <div class="service-card-seller">
          <div class="avatar avatar-xs">${svc.avatar || svc.seller[0]}</div>
          <div>
            <div class="service-card-seller-name">${svc.seller}</div>
            <div class="service-card-seller-level">${svc.level}</div>
          </div>
        </div>
        <div class="service-card-title">${svc.title}</div>
        <div class="service-card-rating">
          <span class="star">★</span>
          <span class="service-card-rating-val">${svc.rating}</span>
          <span class="service-card-rating-count">(${svc.reviews})</span>
        </div>
        <div class="service-card-footer">
          <div>
            <div class="service-card-price-label">Starting from</div>
            <div class="service-card-price">$${svc.price}</div>
          </div>
          <button class="service-card-wishlist" onclick="event.stopPropagation(); this.classList.toggle('active'); Toast.success(this.classList.contains('active') ? 'Saved to wishlist' : 'Removed from wishlist')">♡</button>
        </div>
      </div>
    </div>
  `;
}

// ── Render Order Row ──
function renderOrderRow(o) {
  return `
    <tr>
      <td><span class="fw-semibold text-brand">${o.id}</span></td>
      <td>${o.title}</td>
      <td>${o.client}</td>
      <td>${statusBadge(o.status)}</td>
      <td><span class="fw-semibold">$${o.amount}</span></td>
      <td>${o.deadline}</td>
      <td>
        <div class="table-actions">
          <button class="action-btn" title="View" onclick="Toast.info('Opening order ${o.id}')">👁</button>
          <button class="action-btn" title="Chat" onclick="location.href='${getRootPath()}chat/chat.html'">💬</button>
        </div>
      </td>
    </tr>
  `;
}

// ── Render User Row (Admin) ──
function renderUserRow(u) {
  return `
    <tr>
      <td>
        <div class="flex items-center gap-3">
          <div class="avatar avatar-sm">${u.avatar}</div>
          <div>
            <div class="fw-semibold">${u.name}</div>
            <div class="text-xs text-muted">${u.email}</div>
          </div>
        </div>
      </td>
      <td><span class="badge ${u.role === 'freelancer' ? 'badge-primary' : 'badge-teal'}">${u.role}</span></td>
      <td>${u.joined}</td>
      <td>${u.orders}</td>
      <td>${statusBadge(u.status)}</td>
      <td>
        <div class="table-actions">
          <button class="action-btn" title="View" onclick="Toast.info('Viewing ${u.name}')">👁</button>
          <button class="action-btn" title="Edit" onclick="Toast.info('Editing ${u.name}')">✏️</button>
          <button class="action-btn danger" title="Suspend" onclick="Toast.warning('${u.name} suspended')">🚫</button>
        </div>
      </td>
    </tr>
  `;
}

// ── Mini Chart (SVG Sparkline) ──
function renderSparkline(data, color = 'var(--brand-primary)') {
  const w = 120, h = 40;
  const max = Math.max(...data), min = Math.min(...data);
  const range = max - min || 1;
  const pts = data.map((v, i) => {
    const x = (i / (data.length - 1)) * w;
    const y = h - ((v - min) / range) * (h - 4) - 2;
    return `${x},${y}`;
  }).join(' ');
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
    <polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
  </svg>`;
}

// ── Export ──
window.MOCK_ORDERS   = MOCK_ORDERS;
window.MOCK_SERVICES = MOCK_SERVICES;
window.MOCK_USERS    = MOCK_USERS;
window.statusBadge       = statusBadge;
window.renderServiceCard = renderServiceCard;
window.renderOrderRow    = renderOrderRow;
window.renderUserRow     = renderUserRow;
window.renderSparkline   = renderSparkline;
