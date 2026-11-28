const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const UI_CONFIG = (() => {
  const el = document.getElementById('ui-config');
  if (!el) return {};
  try {
    return JSON.parse(el.textContent || '{}');
  } catch {
    return {};
  }
})();

async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { 'Content-Type': 'application/json' }, ...opts });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail;
    throw new Error(msg || res.statusText || UI_CONFIG?.messages?.error || 'Request failed');
  }
  return data;
}

function toast(msg) {
  const t = $('#toast');
  if (!t || !msg) return;
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => {
    t.hidden = true;
  }, 2600);
}

function rememberArticleId(id) {
  if (!id) return;
  try {
    localStorage.setItem('lede_current_article_id', String(id));
  } catch {
    // Ignore storage quota / privacy mode failures.
  }
}

function syncRailLinks() {
  let savedId = null;
  try {
    savedId = localStorage.getItem('lede_current_article_id');
  } catch {
    savedId = null;
  }
  const insights = $('#nav-insights');
  if (savedId && insights && insights.getAttribute('href') === (UI_CONFIG?.routes?.insights_index || '/insights')) {
    insights.setAttribute('href', `/articles/${savedId}/insights`);
  }
}

syncRailLinks();
