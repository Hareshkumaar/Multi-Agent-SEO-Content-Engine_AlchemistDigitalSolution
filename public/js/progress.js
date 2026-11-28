// New brief page (idle + running): validation, segmented mode, collapsible URLs, SSE progress stream.
(() => {
  const form = $('#brief-form');
  if (!form) return;

  const limits = UI_CONFIG.limits || {};
  const agents = UI_CONFIG.agents || [];
  const progressCfg = UI_CONFIG.progress || {};
  const pageCfg = UI_CONFIG.pages?.new_brief || {};
  const reviewRoute = UI_CONFIG.routes?.review || '/articles/{id}/review';

  const topicInput = $('#topic');
  const topicCount = $('#topic-count');
  const generateBtn = $('#generate');
  const generateLabel = $('.btn__label', generateBtn);
  const statusEl = $('#status');
  const progressCard = $('#progress-card');
  const retryWrap = $('#retry-wrap');
  const retryBtn = $('#retry-btn');
  const modeInput = $('#mode-input');
  const modeBtns = $$('[data-mode-btn]');
  const urlsToggle = $('#urls-toggle');
  const urlsWrap = $('#urls-wrap');

  const stepEl = (id) => $(`[data-step="${id}"]`);
  const stepPercents = (() => {
    const map = {};
    const total = Math.max(agents.length, 1);
    agents.forEach((a, idx) => {
      map[a.id] = Math.round(((idx + 1.5) / (total + 1)) * 100);
    });
    return map;
  })();

  function updateTopicState(locked = false) {
    const len = topicInput.value.length;
    const trimmedLen = topicInput.value.trim().length;
    topicCount.textContent = String(len);
    const invalid = trimmedLen < (limits.topic_min || 5);
    const shouldDisable = locked || invalid;
    generateBtn.disabled = shouldDisable;
    generateBtn.setAttribute('aria-disabled', shouldDisable ? 'true' : 'false');
  }

  topicInput.addEventListener('input', () => updateTopicState(false));
  updateTopicState(false);

  modeBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      if (btn.disabled) return;
      const val = btn.dataset.modeBtn;
      modeInput.value = val;
      modeBtns.forEach((b) => {
        const active = b.dataset.modeBtn === val;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-checked', active ? 'true' : 'false');
      });
    });
  });

  if (urlsToggle && urlsWrap) {
    urlsToggle.addEventListener('click', () => {
      const expanded = urlsToggle.getAttribute('aria-expanded') === 'true';
      urlsToggle.setAttribute('aria-expanded', expanded ? 'false' : 'true');
      urlsWrap.hidden = expanded;
    });
  }

  function setLocked(locked) {
    $$('.field', form).forEach((el) => {
      el.disabled = locked;
      el.readOnly = locked;
    });
    modeBtns.forEach((b) => {
      b.disabled = locked;
    });
    if (urlsToggle) urlsToggle.disabled = locked;
    if (generateLabel) {
      generateLabel.textContent = locked
        ? (pageCfg.running_label || '')
        : (pageCfg.generate_label || '');
    }
    updateTopicState(locked);
  }

  function resetTimeline() {
    agents.forEach((a) => markStep(a.id, ''));
    statusEl.classList.remove('is-error');
    statusEl.textContent = progressCfg.idle_message || '';
    if (retryWrap) retryWrap.hidden = true;
  }

  function markStep(nodeId, state, noteOverride = '', pctOverride = null) {
    const el = stepEl(nodeId);
    if (!el) return;
    el.classList.remove('is-active', 'is-done');
    if (state) el.classList.add(state);

    const nowEl = $('.step__now', el);
    const noteEl = $('[data-note]', el);
    const barWrap = $('.step__bar', el);
    const barInner = $('[data-step-bar]', el);
    const barRole = $('.bar', el);

    if (state === 'is-active') {
      const desc = noteOverride || el.dataset.runningDesc || '';
      const pct = pctOverride ?? stepPercents[nodeId] ?? 50;
      if (nowEl) nowEl.hidden = false;
      if (noteEl) {
        noteEl.textContent = desc;
        noteEl.hidden = !desc;
      }
      if (barWrap) barWrap.hidden = false;
      if (barInner) barInner.style.setProperty('--v', String(pct));
      if (barRole) barRole.setAttribute('aria-valuenow', String(pct));
    } else {
      if (nowEl) nowEl.hidden = true;
      if (noteEl) {
        noteEl.textContent = '';
        noteEl.hidden = true;
      }
      if (barWrap) barWrap.hidden = true;
    }
  }

  function fail(message) {
    statusEl.textContent = message || progressCfg.error || '';
    statusEl.classList.add('is-error');
    if (retryWrap) retryWrap.hidden = false;
    setLocked(false);
  }

  if (retryBtn) {
    retryBtn.addEventListener('click', () => {
      resetTimeline();
      setLocked(false);
      topicInput.focus();
    });
  }

  function handleEvent(ev) {
    if (ev.article_id) rememberArticleId(ev.article_id);
    if (ev.node === 'error') {
      return fail(ev.error || ev.message || progressCfg.error);
    }
    if (ev.node === 'done') {
      agents.forEach((a) => markStep(a.id, 'is-done'));
      statusEl.textContent = ev.detail || progressCfg.done_message || '';
      const target = reviewRoute.replace('{id}', String(ev.article_id));
      setTimeout(() => {
        window.location.href = target;
      }, 1000);
      return;
    }
    if (ev.node !== 'start') {
      markStep(ev.node, 'is-done');
    }
    if (ev.next && ev.next !== 'done') {
      const revising = ev.node === 'critic';
      if (revising) {
        markStep('critic', '');
      }
      const nextAgent = agents.find((a) => a.id === ev.next);
      markStep(
        ev.next,
        'is-active',
        revising ? (progressCfg.revision_message || '') : (nextAgent?.active_description || '')
      );
      statusEl.textContent = ev.detail || nextAgent?.running_detail || '';
    }
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const raw = Object.fromEntries(new FormData(form));
    if ((raw.topic || '').trim().length < (limits.topic_min || 5)) {
      topicInput.focus();
      return;
    }
    const payload = {
      topic: raw.topic.trim(),
      audience: (raw.audience || '').trim() || UI_CONFIG.defaults?.audience || '',
      tone: raw.tone || UI_CONFIG.defaults?.tone || '',
      mode: raw.mode || UI_CONFIG.defaults?.mode || 'english',
      reference_urls: (raw.reference_urls || '')
        .split('\n')
        .map((s) => s.trim())
        .filter(Boolean),
    };

    resetTimeline();
    setLocked(true);
    statusEl.textContent = progressCfg.starting_message || '';

    if (window.matchMedia('(max-width: 700px)').matches && progressCard) {
      const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      progressCard.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
    }

    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        const msg = Array.isArray(errBody.detail) ? errBody.detail[0]?.msg : errBody.detail;
        throw new Error(msg || res.statusText || progressCfg.error);
      }
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = '';
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split('\n\n');
        buf = parts.pop() || '';
        for (const chunk of parts) {
          const line = chunk.split('\n').find((l) => l.startsWith('data: '));
          if (line) handleEvent(JSON.parse(line.slice(6)));
        }
      }
    } catch (err) {
      fail(err.message || progressCfg.error);
    }
  });
})();
