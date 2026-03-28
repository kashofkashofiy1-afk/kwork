/* ============================================
   FREELANCE PLATFORM — CHAT.JS
   Messenger-style chat functionality
   ============================================ */

"use strict";

const MOCK_CONVERSATIONS = [
  { id: 1, name: 'Sara Kim', role: 'Freelancer', avatar: 'SK', online: true, lastMsg: "I've uploaded the first draft. Please review!", lastTime: '2m ago', unread: 2, orderId: 'ORD-0042', orderTitle: 'Logo Design Package' },
  { id: 2, name: 'James Dev', role: 'Freelancer', avatar: 'JD', online: false, lastMsg: "Sure, I can start on Monday.", lastTime: '1h ago', unread: 0, orderId: 'ORD-0039', orderTitle: 'Web App Development' },
  { id: 3, name: 'Alex Johnson', role: 'Client', avatar: 'AJ', online: true, lastMsg: "Thanks! The design looks great.", lastTime: '3h ago', unread: 0, orderId: 'ORD-0040', orderTitle: 'UI/UX Design' },
  { id: 4, name: 'Priya Patel', role: 'Freelancer', avatar: 'PP', online: false, lastMsg: "Delivery is almost ready.", lastTime: 'Yesterday', unread: 0, orderId: 'ORD-0038', orderTitle: 'SEO Campaign' },
  { id: 5, name: 'Emma Davis', role: 'Client', avatar: 'ED', online: true, lastMsg: "Can we schedule a call?", lastTime: '2d ago', unread: 0, orderId: null, orderTitle: null },
];

const MOCK_MESSAGES = {
  1: [
    { id: 1, sender: 'other', text: "Hi! I've reviewed your brief and I'm excited to work on your logo.", time: '10:00 AM', type: 'text' },
    { id: 2, sender: 'me', text: "Great! I really liked your portfolio. Looking forward to seeing your concepts.", time: '10:05 AM', type: 'text' },
    { id: 3, sender: 'other', text: "I have a few questions about your brand colors and industry. Can you share more details?", time: '10:07 AM', type: 'text' },
    { id: 4, sender: 'me', text: "Sure! We're in fintech, targeting professionals. Colors should feel trustworthy — navy blue, white, maybe a gold accent.", time: '10:12 AM', type: 'text' },
    { id: 5, sender: 'other', text: "Perfect. I'll work on 3 initial concepts and have them ready by tomorrow.", time: '10:15 AM', type: 'text' },
    { id: 6, sender: 'me', text: "Sounds great, thank you!", time: '10:16 AM', type: 'text' },
    { id: 7, sender: 'other', text: "I've uploaded the first draft. Please review!", time: '2:30 PM', type: 'text' },
  ],
  2: [
    { id: 1, sender: 'me', text: "Hello James! I'd like to discuss the web app project.", time: 'Yesterday 3:00 PM', type: 'text' },
    { id: 2, sender: 'other', text: "Hi! Absolutely. What kind of app are you looking to build?", time: 'Yesterday 3:05 PM', type: 'text' },
    { id: 3, sender: 'me', text: "A SaaS platform for project management, similar to Asana but more focused on freelancers.", time: 'Yesterday 3:10 PM', type: 'text' },
    { id: 4, sender: 'other', text: "Sounds interesting! I have experience with similar projects. Sure, I can start on Monday.", time: '1h ago', type: 'text' },
  ],
};

let activeConvId = 1;
let isTyping = false;
let typingTimeout = null;

// ── Render conversation list ──
function renderConversations(conversations) {
  const list = document.getElementById('conv-list-body');
  if (!list) return;
  list.innerHTML = conversations.map(conv => `
    <div class="conv-item ${conv.id === activeConvId ? 'active' : ''}" 
         onclick="openConversation(${conv.id})" id="conv-item-${conv.id}">
      <div class="conv-item-avatar">
        <div class="avatar avatar-md">${conv.avatar}</div>
        ${conv.online ? '<div class="conv-online-dot"></div>' : ''}
      </div>
      <div class="conv-item-body">
        <div class="conv-item-top">
          <span class="conv-item-name">${conv.name}</span>
          <span class="conv-item-time">${conv.lastTime}</span>
        </div>
        <div class="flex items-center">
          <span class="conv-item-preview">${conv.lastMsg}</span>
          ${conv.unread ? `<span class="conv-item-unread">${conv.unread}</span>` : ''}
        </div>
      </div>
    </div>
  `).join('');
}

// ── Render messages ──
function renderMessages(convId) {
  const area = document.getElementById('chat-messages');
  if (!area) return;
  const msgs = MOCK_MESSAGES[convId] || [];

  area.innerHTML = `
    <div class="date-separator">Today</div>
    ${msgs.map(msg => renderMessage(msg)).join('')}
  `;
  area.scrollTop = area.scrollHeight;
}

function renderMessage(msg) {
  const isSent = msg.sender === 'me';
  return `
    <div class="message-row ${isSent ? 'sent' : 'received'}">
      ${!isSent ? `<div class="msg-avatar"><div class="avatar avatar-sm">${getConv(activeConvId)?.avatar || '?'}</div></div>` : ''}
      <div>
        <div class="message-bubble">${escapeHtml(msg.text)}</div>
        <div class="message-time">${msg.time}${isSent ? ' ✓✓' : ''}</div>
      </div>
    </div>
  `;
}

function getConv(id) {
  return MOCK_CONVERSATIONS.find(c => c.id === id);
}

// ── Open conversation ──
function openConversation(convId) {
  activeConvId = convId;
  const conv = getConv(convId);
  if (!conv) return;

  // Update active state
  document.querySelectorAll('.conv-item').forEach(el => el.classList.remove('active'));
  document.getElementById('conv-item-' + convId)?.classList.add('active');

  // Update header
  const nameEl   = document.getElementById('chat-header-name');
  const statusEl = document.getElementById('chat-header-status');
  if (nameEl)   nameEl.textContent   = conv.name;
  if (statusEl) { statusEl.textContent = conv.online ? '● Online' : '○ Offline'; statusEl.className = 'chat-header-status' + (conv.online ? '' : ' offline'); }

  // Update order panel
  const orderTitle = document.getElementById('chat-order-title');
  const orderBadge = document.getElementById('chat-order-badge');
  if (orderTitle) orderTitle.textContent = conv.orderTitle || 'No active order';
  if (orderBadge) orderBadge.style.display = conv.orderId ? '' : 'none';

  // Clear unread
  conv.unread = 0;
  renderConversations(MOCK_CONVERSATIONS);
  renderMessages(convId);
}

// ── Send message ──
function sendMessage() {
  const input = document.getElementById('chat-input');
  if (!input || !input.value.trim()) return;
  const text = input.value.trim();
  input.value = '';
  autoResizeTextarea(input);

  // Add to messages
  if (!MOCK_MESSAGES[activeConvId]) MOCK_MESSAGES[activeConvId] = [];
  const now = new Date();
  const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  MOCK_MESSAGES[activeConvId].push({ id: Date.now(), sender: 'me', text, time: timeStr, type: 'text' });

  // Update preview
  const conv = getConv(activeConvId);
  if (conv) { conv.lastMsg = text; conv.lastTime = 'just now'; }
  renderConversations(MOCK_CONVERSATIONS);
  renderMessages(activeConvId);

  // Simulate reply after delay
  setTimeout(() => showTypingIndicator(), 1200);
  setTimeout(() => {
    hideTypingIndicator();
    const replies = [
      "Got it, thanks!",
      "Sounds good! I'll get right on that.",
      "Sure, I'll update you shortly.",
      "Understood. Will do!",
      "Thanks for letting me know!"
    ];
    const reply = replies[Math.floor(Math.random() * replies.length)];
    MOCK_MESSAGES[activeConvId].push({ id: Date.now(), sender: 'other', text: reply, time: new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}), type: 'text' });
    if (conv) { conv.lastMsg = reply; conv.lastTime = 'just now'; }
    renderConversations(MOCK_CONVERSATIONS);
    renderMessages(activeConvId);
  }, 3000);
}

function showTypingIndicator() {
  const area = document.getElementById('chat-messages');
  if (!area) return;
  const el = document.createElement('div');
  el.id = 'typing-indicator';
  el.className = 'message-row received';
  el.innerHTML = `
    <div class="msg-avatar"><div class="avatar avatar-sm">${getConv(activeConvId)?.avatar || '?'}</div></div>
    <div class="typing-indicator">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>
  `;
  area.appendChild(el);
  area.scrollTop = area.scrollHeight;
}

function hideTypingIndicator() {
  document.getElementById('typing-indicator')?.remove();
}

function autoResizeTextarea(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// ── Search conversations ──
function searchConversations(query) {
  const filtered = query
    ? MOCK_CONVERSATIONS.filter(c => c.name.toLowerCase().includes(query.toLowerCase()) || c.lastMsg.toLowerCase().includes(query.toLowerCase()))
    : MOCK_CONVERSATIONS;
  renderConversations(filtered);
}

// ── Init chat page ──
function initChat() {
  renderConversations(MOCK_CONVERSATIONS);
  openConversation(1);

  // Send on Enter (not Shift+Enter)
  const input = document.getElementById('chat-input');
  if (input) {
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
    });
    input.addEventListener('input', () => autoResizeTextarea(input));
  }

  // Send button
  document.getElementById('send-btn')?.addEventListener('click', sendMessage);

  // Search
  document.getElementById('conv-search')?.addEventListener('input', (e) => searchConversations(e.target.value));
}

document.addEventListener('DOMContentLoaded', initChat);

window.openConversation = openConversation;
window.sendMessage      = sendMessage;
