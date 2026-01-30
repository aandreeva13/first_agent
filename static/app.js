/* Support Dashboard UI (Tailwind-first) - vanilla JS
 * Backend untouched; uses /api/chat.
 * Icons: lucide (CDN, created via lucide.createIcons())
 */

const API_BASE = '/api';
const CHAT_ENDPOINT = `${API_BASE}/chat`;

let conversationHistory = [];
let currentChatId = null;

const CHAT_HISTORY_KEY = 'chatHistory';
const MAX_RECENT_CHATS = 20;

function $(id) { return document.getElementById(id); }

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = String(text ?? '');
  return div.innerHTML;
}

function formatTime(iso) {
  try {
    const d = iso ? new Date(iso) : new Date();
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

function initials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
  const i = (parts[0]?.[0] || '?') + (parts[1]?.[0] || '');
  return i.toUpperCase();
}

function hashStringToIndex(str, modulo) {
  let h = 0;
  const s = String(str ?? '');
  for (let i = 0; i < s.length; i++) {
    h = (h * 31 + s.charCodeAt(i)) >>> 0;
  }
  return modulo ? (h % modulo) : h;
}

function avatarClassForChat(chat) {
  // Stable “random” gradient per chat id (consistent across reloads)
  const gradients = [
    'bg-gradient-to-br from-indigo-600 to-cyan-500',
    'bg-gradient-to-br from-fuchsia-600 to-rose-500',
    'bg-gradient-to-br from-emerald-600 to-teal-500',
    'bg-gradient-to-br from-amber-500 to-orange-600',
    'bg-gradient-to-br from-sky-600 to-indigo-500',
    'bg-gradient-to-br from-violet-600 to-fuchsia-500',
    'bg-gradient-to-br from-lime-600 to-emerald-500',
    'bg-gradient-to-br from-rose-600 to-orange-500',
  ];
  const key = chat?.id || chat?.title || chat?.customerName || '';
  const idx = hashStringToIndex(key, gradients.length);
  return gradients[idx];
}

function toggleTheme() {
  const html = document.documentElement;
  const isDark = html.getAttribute('data-theme') === 'dark';
  html.setAttribute('data-theme', isDark ? 'light' : 'dark');
  localStorage.setItem('theme', isDark ? 'light' : 'dark');

  // Keep a Tailwind-friendly 'dark' class too (optional)
  document.documentElement.classList.toggle('dark', !isDark);
}

function initTheme() {
  const saved = localStorage.getItem('theme');
  const dark = saved === 'dark';
  document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
  document.documentElement.classList.toggle('dark', dark);
}

function toggleNav() { document.body.classList.toggle('nav-open'); }
function closeNav() { document.body.classList.remove('nav-open'); }

function getChatHistory() {
  try {
    const history = localStorage.getItem(CHAT_HISTORY_KEY);
    return history ? JSON.parse(history) : [];
  } catch (e) {
    console.error('Error loading chat history:', e);
    return [];
  }
}

function saveChatHistory(history) {
  try {
    localStorage.setItem(CHAT_HISTORY_KEY, JSON.stringify(history));
  } catch (e) {
    console.error('Error saving chat history:', e);
  }
}

function generateChatId() {
  return 'chat_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

function getChatTitle(messages) {
  if (!messages || messages.length === 0) return 'New chat';
  const firstUserMessage = messages.find(m => m.role === 'user');
  if (firstUserMessage) {
    const full = String(firstUserMessage.content ?? '');
    const title = full.substring(0, 28);
    return title.length < full.length ? title + '…' : title;
  }
  return 'New chat';
}

function getChatPreview(messages) {
  if (!messages || messages.length === 0) return 'No messages yet';
  const last = messages[messages.length - 1];
  if (!last) return 'No messages yet';
  return String(last.content || '').replace(/\s+/g, ' ').trim();
}

function setActiveHeaderFromChat(chat) {
  const nameEl = $('activeCustomerName');
  const statusEl = $('activeStatus');
  const dotEl = $('activeDot');
  const avatarEl = $('activeAvatar');

  if (!chat) {
    nameEl.textContent = 'Customer Support Bot';
    statusEl.textContent = 'Online';
    dotEl.classList.add('online');

    // Reset to default logo (avoid inheriting prior chat gradient)
    avatarEl.textContent = 'CS';
    avatarEl.className = 'h-9 w-9 rounded-2xl bg-gradient-to-br from-indigo-600 to-cyan-500 text-white font-extrabold flex items-center justify-center shadow-sm select-none';
    return;
  }

  const name = chat.customerName || chat.title || 'Customer';
  nameEl.textContent = name;

  const online = Boolean(chat.isOnline);
  statusEl.textContent = online ? 'Online' : 'Offline';
  dotEl.classList.toggle('online', online);

  avatarEl.textContent = initials(name);
  avatarEl.className = `sb-avatar ${avatarClassForChat(chat)}`;
}

function saveCurrentChat() {
  if (conversationHistory.length === 0) return;

  const history = getChatHistory();

  if (currentChatId) {
    const idx = history.findIndex(c => c.id === currentChatId);
    if (idx !== -1) {
      history[idx].messages = conversationHistory;
      history[idx].title = getChatTitle(conversationHistory);
      history[idx].customerName = history[idx].customerName || history[idx].title;
      history[idx].preview = getChatPreview(conversationHistory);
      history[idx].updatedAt = new Date().toISOString();
      history[idx].unread = 0;

      const updated = history.splice(idx, 1)[0];
      history.unshift(updated);
    }
  } else {
    const title = getChatTitle(conversationHistory);
    const newChat = {
      id: generateChatId(),
      title,
      customerName: title,
      preview: getChatPreview(conversationHistory),
      messages: conversationHistory,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      unread: 0,
      isOnline: Math.random() > 0.4,
    };
    history.unshift(newChat);
    currentChatId = newChat.id;
  }

  saveChatHistory(history.slice(0, MAX_RECENT_CHATS));
  renderConversations();
}

function dayBucket(iso) {
  if (!iso) return 'Recent';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return 'Recent';

  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const startOfYesterday = new Date(startOfToday);
  startOfYesterday.setDate(startOfToday.getDate() - 1);

  if (d >= startOfToday) return 'Today';
  if (d >= startOfYesterday) return 'Yesterday';
  return 'Earlier';
}

function chatTitle(chat) {
  // Title: prefer stored customerName/title; otherwise derive from first user message.
  if (chat.customerName) return String(chat.customerName);
  if (chat.title) return String(chat.title);

  const msgs = chat.messages || [];
  const firstUser = msgs.find(m => m.role === 'user' && String(m.content || '').trim());
  if (firstUser) {
    const t = String(firstUser.content).replace(/\s+/g, ' ').trim();
    return t || 'New chat';
  }

  return 'New chat';
}

function chatSubtext(chat) {
  const preview = chat.preview || getChatPreview(chat.messages);
  return String(preview || '').replace(/\s+/g, ' ').trim();
}

function deleteChatById(chatId) {
  const history = getChatHistory();
  const next = history.filter(c => c.id !== chatId);
  saveChatHistory(next);

  if (currentChatId === chatId) {
    // If the active chat was deleted, reset to new chat.
    currentChatId = null;
    conversationHistory = [];
    clearThread();
    setActiveHeaderFromChat(null);
  }

  renderConversations();
}

function renderChatHistoryGroup(label, chats) {
  if (!chats.length) return '';

  const items = chats.map(chat => {
    const title = chatTitle(chat);
    const sub = chatSubtext(chat);
    const time = formatTime(chat.updatedAt);
    const unread = Number(chat.unread || 0);
    const isActive = chat.id === currentChatId;

    const avatarClass = avatarClassForChat(chat);

    return `
      <div class="sb-row ${isActive ? 'is-active' : ''}" data-chat-id="${chat.id}">
        <button class="min-w-0 flex-1 flex items-center gap-3" type="button" onclick="loadChatById('${chat.id}')">
          <div class="sb-avatar ${avatarClass}">${escapeHtml(initials(title))}</div>
          <div class="min-w-0 flex-1">
            <div class="flex items-center justify-between gap-2">
              <div class="truncate text-[14px] font-semibold text-slate-900 dark:text-slate-100">${escapeHtml(title)}</div>
              <div class="shrink-0 text-[12px] font-semibold text-slate-500 dark:text-slate-400">${escapeHtml(time)}</div>
            </div>
            <div class="flex items-center justify-between gap-2 mt-0.5">
              <div class="truncate text-[13px] font-medium text-slate-500 dark:text-slate-400">${escapeHtml(sub)}</div>
              ${unread > 0 ? `<div class="sb-badge">${unread}</div>` : `<div class="h-5 w-5"></div>`}
            </div>
          </div>
        </button>

        <button class="sb-icon-btn shrink-0" type="button" aria-label="Delete chat" onclick="deleteChatById('${chat.id}')">
          <i data-lucide="trash-2" class="h-4 w-4"></i>
        </button>
      </div>
    `;
  }).join('');

  return `
    <div class="pt-2">
      <div class="sb-section-label px-1">${escapeHtml(label)}</div>
      <div class="mt-2 grid gap-2">${items}</div>
    </div>
  `;
}

function renderConversations() {
  const history = getChatHistory();
  const container = $('recentChatsList');
  const q = String($('convSearch')?.value || '').toLowerCase().trim();

  const filtered = history.filter(c => {
    if (!q) return true;
    return String(chatTitle(c) || '').toLowerCase().includes(q) || String(chatSubtext(c) || '').toLowerCase().includes(q);
  });

  // Remove “9 active”/inbox wording for personal history.
  const countEl = $('convCount');
  if (countEl) countEl.textContent = filtered.length ? `${filtered.length} chats` : '';

  if (filtered.length === 0) {
    container.innerHTML = `<div class="py-3 text-sm font-semibold text-slate-500 dark:text-slate-400">No chat history yet</div>`;
    return;
  }

  // Grouping: Today / Yesterday / Earlier, else fall back to Recent.
  const buckets = {
    Today: [],
    Yesterday: [],
    Earlier: [],
    Recent: [],
  };

  for (const chat of filtered) {
    const b = dayBucket(chat.updatedAt);
    (buckets[b] || buckets.Recent).push(chat);
  }

  const html = [
    renderChatHistoryGroup('Today', buckets.Today),
    renderChatHistoryGroup('Yesterday', buckets.Yesterday),
    renderChatHistoryGroup('Earlier', buckets.Earlier),
    (!buckets.Today.length && !buckets.Yesterday.length && !buckets.Earlier.length)
      ? renderChatHistoryGroup('Recent', buckets.Recent)
      : ''
  ].join('');

  container.innerHTML = html;

  // Re-render lucide icons for newly injected trash buttons.
  initIcons();
}

function clearThread() { $('messagesContainer').innerHTML = ''; }

function renderBotContent(rawText) {
  const text = String(rawText ?? '');

  if (window.marked && window.DOMPurify) {
    marked.setOptions({ gfm: true, breaks: true, headerIds: false, mangle: false });
    const html = marked.parse(text);
    return DOMPurify.sanitize(html, {
      USE_PROFILES: { html: true },
      FORBID_TAGS: ['style', 'script', 'iframe', 'object', 'embed'],
      FORBID_ATTR: ['style', 'onerror', 'onload'],
    });
  }

  return escapeHtml(text).replace(/\n/g, '<br>');
}

function looksLikeProductList(text) {
  const t = String(text || '');
  const hits = [
    /\bPrice\s*:\s*/gi,
    /\bIn Stock\s*:\s*/gi,
    /\bWarranty\s*:\s*/gi,
    /\bCategory\s*:\s*/gi,
    /\bBrand\s*:\s*/gi,
    /\bID\s*:\s*/gi,
  ].reduce((acc, re) => acc + (t.match(re)?.length || 0), 0);
  return hits >= 4;
}

function tryParseProductCards(text) {
  const t = String(text || '').trim();
  if (!t) return null;

  const blocks = t.split(/\n\s*\n+/).map(b => b.trim()).filter(Boolean);
  if (blocks.length < 2) return null;

  const toNumber = (s) => {
    const n = Number(String(s ?? '').replace(/[^0-9.\-]/g, ''));
    return Number.isFinite(n) ? n : null;
  };

  const formatMoney = (s) => {
    const n = toNumber(s);
    if (n === null) return String(s || '').trim();
    try {
      return new Intl.NumberFormat(undefined, { style: 'currency', currency: 'USD' }).format(n);
    } catch {
      return `$${n.toFixed(2)}`;
    }
  };

  const normalizeStock = (s) => {
    const raw = String(s || '').trim();
    const n = toNumber(raw);
    if (n === null) return raw;
    return `${n}`;
  };

  const normalizeKey = (k) => String(k || '').trim().toLowerCase();

  const products = [];
  for (const block of blocks) {
    const lines = block.split(/\n+/).map(l => l.trim()).filter(Boolean);
    if (lines.length < 2) continue;

    const name = lines[0];
    const fields = {};
    for (const line of lines.slice(1)) {
      const m = line.match(/^([A-Za-z][A-Za-z ]+):\s*(.*)$/);
      if (!m) continue;
      fields[normalizeKey(m[1])] = String(m[2] ?? '').trim();
    }

    const priceRaw = fields['price'] || '';
    const stockRaw = fields['in stock'] || fields['stock'] || '';

    if (!priceRaw && !stockRaw) continue;

    products.push({
      name,
      brand: fields['brand'] || '',
      id: fields['id'] || fields['product id'] || '',
      price: priceRaw,
      stock: stockRaw,
      warranty: fields['warranty'] || '',
      category: fields['category'] || '',
    });
  }

  if (products.length < 2) return null;

  const rows = products.map(p => {
    const stock = normalizeStock(p.stock);
    const price = formatMoney(p.price);

    const inStockN = toNumber(stock);
    const stockTone = (inStockN !== null && inStockN <= 0)
      ? 'bg-rose-50 text-rose-700 border-rose-100 dark:bg-rose-500/10 dark:text-rose-200 dark:border-rose-500/20'
      : 'bg-emerald-50 text-emerald-700 border-emerald-100 dark:bg-emerald-500/10 dark:text-emerald-200 dark:border-emerald-500/20';

    const stockBadge = stock
      ? `<span class="inline-flex items-center rounded-full border px-2 py-0.5 text-[12px] font-semibold ${stockTone}">${escapeHtml(stock)} in stock</span>`
      : '';

    const meta = [
      p.brand ? escapeHtml(p.brand) : '',
      (!p.brand && p.category) ? escapeHtml(p.category) : '',
    ].filter(Boolean).join(' • ');

    return `
      <div class="rounded-2xl border border-slate-200/60 bg-white p-3 shadow-sm dark:bg-slate-900/40 dark:border-slate-700/60">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <div class="font-semibold text-[14px] text-slate-900 truncate dark:text-slate-100">${escapeHtml(p.name)}</div>
            ${meta ? `<div class="mt-0.5 text-[13px] font-medium text-slate-500 dark:text-slate-400">${meta}</div>` : ''}
          </div>
          <div class="shrink-0 text-right">
            <div class="font-semibold text-[14px] text-slate-900 dark:text-slate-100 tabular-nums">${escapeHtml(price)}</div>
            <div class="mt-1">${stockBadge}</div>
          </div>
        </div>

        <div class="mt-2 flex flex-wrap gap-2">
          ${p.warranty ? `<span class="inline-flex items-center rounded-lg border border-slate-200/60 bg-slate-50 px-2 py-0.5 text-[12px] font-semibold text-slate-700 dark:bg-slate-800/40 dark:text-slate-200 dark:border-slate-700/60">Warranty: ${escapeHtml(p.warranty)}</span>` : ''}
          ${p.id ? `<span class="inline-flex items-center rounded-lg border border-slate-200/60 bg-slate-50 px-2 py-0.5 font-mono text-[12px] text-slate-700 dark:bg-slate-800/40 dark:text-slate-200 dark:border-slate-700/60">ID: ${escapeHtml(p.id)}</span>` : ''}
          ${(!p.brand && p.category) ? `<span class="inline-flex items-center rounded-lg border border-slate-200/60 bg-slate-50 px-2 py-0.5 text-[12px] font-semibold text-slate-700 dark:bg-slate-800/40 dark:text-slate-200 dark:border-slate-700/60">Category: ${escapeHtml(p.category)}</span>` : ''}
        </div>
      </div>
    `;
  }).join('');

  return `<div class="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">${rows}</div>`;
}

function renderTyping(on) {
  const el = $('typingIndicator');
  if (!el) return;
  el.classList.toggle('hidden', !on);
}

function addMessageToDOM({ role, content, createdAt }) {
  const container = $('messagesContainer');
  const row = document.createElement('div');

  const d = createdAt ? new Date(createdAt) : new Date();
  const time = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  const bubbleInner = (role === 'user')
    ? escapeHtml(content)
    : (() => {
        const text = String(content ?? '');
        if (looksLikeProductList(text)) {
          const cards = tryParseProductCards(text);
          if (cards) return cards;
        }
        return renderBotContent(text);
      })();

  if (role === 'user') {
    row.className = 'flex justify-end';
    row.innerHTML = `
      <div class="flex items-end gap-2 max-w-full">
        <div class="flex flex-col items-end gap-1">
          <div class="sb-bubble sb-bubble-user">${bubbleInner}</div>
          <div class="text-[12px] font-semibold text-slate-500 dark:text-slate-400">${escapeHtml(time)}</div>
        </div>
      </div>
    `;
  } else {
    row.className = 'flex justify-start';
    row.innerHTML = `
      <div class="flex items-end gap-2 max-w-full">
        <div class="sb-avatar" aria-hidden="true">B</div>
        <div class="flex flex-col items-start gap-1">
          <div class="sb-bubble">${bubbleInner}</div>
          <div class="text-[12px] font-semibold text-slate-500 dark:text-slate-400">${escapeHtml(time)}</div>
        </div>
      </div>
    `;
  }

  container.appendChild(row);

  const thread = $('chatContainer');
  thread.scrollTop = thread.scrollHeight;
}

function loadChatById(chatId) {
  const history = getChatHistory();
  const chat = history.find(c => c.id === chatId);
  if (!chat) return;

  currentChatId = chatId;
  conversationHistory = chat.messages || [];

  clearThread();
  (chat.messages || []).forEach(m => addMessageToDOM(m));

  // Mark as read
  chat.unread = 0;
  saveChatHistory(history);

  setActiveHeaderFromChat(chat);
  renderConversations();
  closeNav();
}

function newChat() {
  if (conversationHistory.length > 0) saveCurrentChat();

  conversationHistory = [];
  currentChatId = null;

  clearThread();
  setActiveHeaderFromChat(null);
  renderConversations();
}

function sendSuggestion(text) {
  const input = $('chatInput');
  input.value = text;
  autoResizeTextarea();
  sendMessage();
}

function autoResizeTextarea() {
  const textarea = $('chatInput');
  textarea.style.height = 'auto';
  textarea.style.height = Math.min(textarea.scrollHeight, 140) + 'px';
}

function handleKeyDown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
}

function addUserMessage(content) {
  const now = new Date().toISOString();
  addMessageToDOM({ role: 'user', content, createdAt: now });
  conversationHistory.push({ role: 'user', content, createdAt: now });
  saveCurrentChat();
}

function addBotMessage(content) {
  const now = new Date().toISOString();
  addMessageToDOM({ role: 'bot', content, createdAt: now });
  conversationHistory.push({ role: 'bot', content, createdAt: now });
  saveCurrentChat();
  renderConversations();
}

function sendMessage() {
  const input = $('chatInput');
  const message = input.value.trim();
  if (!message) return;

  addUserMessage(message);
  input.value = '';
  autoResizeTextarea();

  renderTyping(true);
  setTimeout(() => processUserMessage(message), 150);
}

async function processUserMessage(message) {
  try {
    const response = await fetch(CHAT_ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    });

    const data = await response.json();

    if (response.ok) {
      addBotMessage(data.answer);
    } else {
      addBotMessage(data.error || 'Request failed.');
    }
  } catch (error) {
    addBotMessage('Error connecting to server. Please try again.');
  } finally {
    renderTyping(false);
  }
}

function bootstrapDemoIfEmpty() {
  const history = getChatHistory();
  if (history.length > 0) return;

  const now = new Date().toISOString();

  saveChatHistory([
    {
      id: generateChatId(),
      title: 'Jane Smith',
      customerName: 'Jane Smith',
      preview: 'I need help with my order status.',
      messages: [
        { role: 'user', content: 'Hi, I need help with my order status.', createdAt: now },
        { role: 'bot', content: 'Sure — share your order ID and I will check it.', createdAt: now },
      ],
      createdAt: now,
      updatedAt: now,
      unread: 2,
      isOnline: true,
    },
  ]);
}

function initIcons() {
  // lucide is loaded via CDN in index.html
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    window.lucide.createIcons();
  }
}

window.toggleTheme = toggleTheme;
window.toggleNav = toggleNav;
window.closeNav = closeNav;
window.newChat = newChat;
window.loadChatById = loadChatById;
window.deleteChatById = deleteChatById;
window.renderConversations = renderConversations;
window.sendSuggestion = sendSuggestion;
window.handleKeyDown = handleKeyDown;
window.sendMessage = sendMessage;

window.addEventListener('load', () => {
  initTheme();
  bootstrapDemoIfEmpty();

  $('chatInput')?.addEventListener('input', autoResizeTextarea);

  renderConversations();

  // Always start fresh on reload.
  newChat();

  initIcons();
});
