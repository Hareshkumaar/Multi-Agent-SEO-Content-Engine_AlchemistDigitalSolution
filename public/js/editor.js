// Review & Edit page: draft -> edit -> approved -> published transitions, in-place HTML<->Markdown editing, exports, and copy link.
(() => {
  const root = $('#review-root');
  if (!root) return;

  const articleEl = $('#article-data');
  let article = JSON.parse(articleEl?.textContent || '{}');
  const id = article.id || root.dataset.id;
  rememberArticleId(id);

  const pagesCfg = UI_CONFIG.pages?.review || {};
  const msgCfg = UI_CONFIG.messages?.status || {};
  const actionsCfg = UI_CONFIG.actions || {};
  const exportsCfg = UI_CONFIG.exports || [];
  const stepsCfg = UI_CONFIG.steps || [];
  const statusLabels = UI_CONFIG.status_labels || {};
  const toastsCfg = UI_CONFIG.toasts || {};

  const statusChip = $('#article-status-chip');
  const stepperEl = $('#stepper');
  const statusMsgEl = $('#status-message');
  const liveNowEl = $('#live-now');
  const publishedTimeEl = $('#published-time');
  const slugUrlEl = $('#slug-url');
  const copyLinkBtn = $('#copy-link');
  const editorModeChip = $('#editor-mode-chip');
  const actionsEl = $('#article-actions');
  const bodyWrapEl = $('#article-body-wrap');
  const bodyEl = $('#article-body');
  const moreWrapEl = $('#article-more');
  const moreBtnEl = $('#toggle-more');
  let isExpandedMobile = false;

  const draftStorageKey = `lede_edit_${id}`;
  const editorState = {
    original: article.content_markdown || '',
    value: article.content_markdown || '',
  };
  let isEditing = root.dataset.editMode === 'true' && article.status === 'draft';

  function syncSeeMore() {
    if (!bodyWrapEl || !bodyEl || !moreWrapEl || !moreBtnEl) return;
    const isMobile = window.matchMedia('(max-width: 700px)').matches;
    if (!isMobile || isEditing) {
      bodyWrapEl.classList.remove('is-collapsed');
      moreWrapEl.hidden = true;
      return;
    }
    const needsCollapse = bodyEl.scrollHeight > 390;
    if (!needsCollapse) {
      bodyWrapEl.classList.remove('is-collapsed');
      moreWrapEl.hidden = true;
      return;
    }
    moreWrapEl.hidden = false;
    bodyWrapEl.classList.toggle('is-collapsed', !isExpandedMobile);
    moreBtnEl.setAttribute('aria-expanded', isExpandedMobile ? 'true' : 'false');
    const lbl = $('.btn__label', moreBtnEl);
    if (lbl) {
      lbl.textContent = isExpandedMobile
        ? (pagesCfg.see_less_label || '')
        : (pagesCfg.see_more_label || '');
    }
  }

  function renderMarkdown(md) {
    if (!bodyEl) return;
    const html = typeof marked !== 'undefined' ? marked.parse(md || '') : (md || '');
    bodyEl.innerHTML = typeof DOMPurify !== 'undefined' ? DOMPurify.sanitize(html) : html;
    syncSeeMore();
  }

  function inlineToMarkdown(node) {
    if (node.nodeType === Node.TEXT_NODE) {
      return node.textContent;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return '';
    const tag = node.tagName.toLowerCase();
    if (tag === 'br') return '\n';
    const inner = [...node.childNodes].map(inlineToMarkdown).join('');
    if (tag === 'strong' || tag === 'b') return inner ? `**${inner}**` : '';
    if (tag === 'em' || tag === 'i') return inner ? `*${inner}*` : '';
    if (tag === 'code') return inner ? `\`${inner}\`` : '';
    if (tag === 'a') {
      const href = node.getAttribute('href') || '';
      return href ? `[${inner}](${href})` : inner;
    }
    return inner;
  }

  function htmlToMarkdown(container) {
    const blocks = [];
    const walk = (node) => {
      if (node.nodeType === Node.TEXT_NODE) {
        const txt = node.textContent.trim();
        if (txt) blocks.push(txt);
        return;
      }
      if (node.nodeType !== Node.ELEMENT_NODE) return;
      const tag = node.tagName.toLowerCase();
      if (/^h[1-6]$/.test(tag)) {
        const level = Number(tag[1]);
        const text = inlineToMarkdown(node).trim();
        if (text) blocks.push(`${'#'.repeat(level)} ${text}`);
      } else if (tag === 'ul') {
        const items = [...node.children]
          .filter((li) => li.tagName.toLowerCase() === 'li')
          .map((li) => `- ${inlineToMarkdown(li).trim()}`)
          .filter((line) => line !== '- ');
        if (items.length) blocks.push(items.join('\n'));
      } else if (tag === 'ol') {
        const items = [...node.children]
          .filter((li) => li.tagName.toLowerCase() === 'li')
          .map((li, idx) => `${idx + 1}. ${inlineToMarkdown(li).trim()}`)
          .filter((line) => !/^\d+\.\s*$/.test(line));
        if (items.length) blocks.push(items.join('\n'));
      } else if (tag === 'blockquote') {
        const text = inlineToMarkdown(node).trim();
        if (text) blocks.push(text.split('\n').map((l) => `> ${l}`).join('\n'));
      } else if (tag === 'pre') {
        blocks.push('```\n' + node.textContent.replace(/\n+$/, '') + '\n```');
      } else if (tag === 'p' || tag === 'div') {
        const hasBlockChildren = [...node.children].some((c) => /^(h[1-6]|p|ul|ol|blockquote|pre|div)$/i.test(c.tagName));
        if (hasBlockChildren) {
          [...node.childNodes].forEach(walk);
        } else {
          const text = inlineToMarkdown(node).trim();
          if (text) blocks.push(text);
        }
      } else {
        const text = inlineToMarkdown(node).trim();
        if (text) blocks.push(text);
      }
    };
    [...container.childNodes].forEach(walk);
    return blocks.join('\n\n').trim();
  }

  function iconSvg(name) {
    const paths = {
      edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/>',
      check: '<path d="M5 12l5 5 9-10"/>',
      close: '<path d="M6 6l12 12M18 6L6 18"/>',
      download: '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
      plus: '<path d="M12 5v14M5 12h14"/>',
    };
    return `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${paths[name] || ''}</svg>`;
  }

  function formatPublishedAt(iso) {
    if (!iso) return '';
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return iso;
    const formatted = new Intl.DateTimeFormat(undefined, {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
    }).format(date);
    return `${pagesCfg.published_prefix || 'Published'} ${formatted}`;
  }

  function computeSteps(status) {
    const idxMap = Object.fromEntries(stepsCfg.map((s, i) => [s.id, i]));
    const cur = idxMap[status] ?? 0;
    return stepsCfg.map((s, i) => {
      let state = 'pending';
      if (status === 'published' || i < cur || (status === 'approved' && i === cur)) state = 'done';
      else if (i === cur || (status === 'approved' && s.id === 'published')) state = 'current';
      const label = state === 'done' ? s.done_label : s.label;
      return { id: s.id, label, state };
    });
  }

  function renderStepper() {
    if (!stepperEl) return;
    const steps = computeSteps(article.status);
    stepperEl.innerHTML = steps
      .map((s) => {
        if (article.status === 'approved' && s.id === 'published') {
          return `<button type="button" class="stepper-pill stepper-pill--${s.state} is-pulsing" data-step-id="${s.id}" data-status="${s.id}" aria-label="${s.label}"><span>${s.label}</span></button>`;
        }
        const check = s.state === 'done' ? iconSvg('check').replace('class="icon"', 'class="icon icon--xs"') : '';
        return `<span class="stepper-pill stepper-pill--${s.state}" data-step-id="${s.id}">${check}<span>${s.label}</span></span>`;
      })
      .join('');

    const publishBtn = $('[data-status="published"]', stepperEl);
    if (publishBtn) {
      publishBtn.addEventListener('click', () => transitionStatus('published'));
    }
  }

  function renderActions() {
    if (!actionsEl) return;
    actionsEl.classList.toggle('article-card__actions--sticky', article.status === 'draft');

    if (article.status === 'draft' || article.status === 'approved') {
      const list = article.status === 'draft'
        ? (isEditing ? (actionsCfg.edit || []) : (actionsCfg.draft || []))
        : (actionsCfg.approved || []);
      actionsEl.innerHTML = list
        .map((btn) => {
          const cls = btn.variant === 'primary' ? 'btn btn--sm' : 'btn btn--dark btn--sm';
          return `<button type="button" class="${cls}" data-action="${btn.id}"><span class="btn__label">${btn.label}</span><span class="btn__dot">${iconSvg(btn.icon)}</span></button>`;
        })
        .join('');

      $$('[data-action]', actionsEl).forEach((el) => {
        el.addEventListener('click', () => handleAction(el.dataset.action));
      });
    } else {
      actionsEl.innerHTML = exportsCfg
        .map((exp) => `<a class="btn btn--dark btn--sm" href="/api/articles/${id}/export?format=${exp.format}" data-export="${exp.format}"><span class="btn__label">${exp.label}</span><span class="btn__dot">${iconSvg(exp.icon)}</span></a>`)
        .join('');
    }
  }

  function renderView() {
    root.dataset.status = article.status;
    root.dataset.editMode = isEditing ? 'true' : 'false';

    if (statusChip) {
      statusChip.textContent = statusLabels[article.status] || article.status;
    }
    renderStepper();

    if (statusMsgEl) {
      statusMsgEl.textContent = isEditing ? (msgCfg.edit || '') : (msgCfg[article.status] || '');
    }

    if (liveNowEl) {
      liveNowEl.hidden = article.status !== 'published';
      if (article.status === 'published') {
        if (publishedTimeEl) publishedTimeEl.textContent = formatPublishedAt(article.published_at);
        if (slugUrlEl) slugUrlEl.textContent = article.slug_url || '';
      }
    }

    if (editorModeChip) {
      editorModeChip.textContent = isEditing ? (pagesCfg.editing_label || '') : (pagesCfg.read_only_label || '');
      editorModeChip.classList.toggle('pill--yellow', isEditing);
    }

    if (bodyEl) {
      bodyEl.classList.toggle('is-editing', isEditing);
      bodyEl.setAttribute('contenteditable', isEditing ? 'true' : 'false');
    }

    renderActions();
    syncSeeMore();
  }

  function enterEditMode() {
    if (article.status !== 'draft') return;
    isEditing = true;
    try {
      const cached = localStorage.getItem(draftStorageKey);
      if (cached !== null) {
        editorState.value = cached;
        renderMarkdown(cached);
      }
    } catch {
      // Ignore storage error.
    }
    renderView();
    if (bodyEl) bodyEl.focus();
  }

  function cancelEditMode() {
    isEditing = false;
    editorState.value = editorState.original;
    try {
      localStorage.removeItem(draftStorageKey);
    } catch {
      // Ignore storage error.
    }
    renderMarkdown(editorState.original);
    renderView();
  }

  async function saveEditsIfNeeded() {
    if (!isEditing || !bodyEl) return;
    const markdown = htmlToMarkdown(bodyEl);
    editorState.value = markdown;
    const updated = await api(`/api/articles/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ content_markdown: markdown }),
    });
    article = { ...article, ...updated, content_markdown: markdown };
    editorState.original = markdown;
    try {
      localStorage.removeItem(draftStorageKey);
    } catch {
      // Ignore storage error.
    }
  }

  async function transitionStatus(nextStatus) {
    try {
      await saveEditsIfNeeded();
      const updated = await api(`/api/articles/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status: nextStatus }),
      });
      article = { ...article, ...updated };
      isEditing = false;
      renderMarkdown(article.content_markdown || editorState.original);
      renderView();
      if (nextStatus === 'published') {
        toast(toastsCfg.published);
      } else if (nextStatus === 'approved') {
        toast(toastsCfg.approved);
      }
    } catch (err) {
      toast(err.message || toastsCfg.error);
    }
  }

  function handleAction(actionId) {
    if (actionId === 'edit') return enterEditMode();
    if (actionId === 'cancel') return cancelEditMode();
    if (actionId === 'approved') return transitionStatus('approved');
    if (actionId === 'publish') return transitionStatus('published');
  }

  if (bodyEl) {
    let initialMd = article.content_markdown || '';
    if (isEditing) {
      try {
        const cached = localStorage.getItem(draftStorageKey);
        if (cached !== null) {
          initialMd = cached;
          editorState.value = cached;
        }
      } catch {
        // Ignore.
      }
    }
    renderMarkdown(initialMd);

    bodyEl.addEventListener('input', () => {
      if (!isEditing) return;
      const md = htmlToMarkdown(bodyEl);
      editorState.value = md;
      try {
        localStorage.setItem(draftStorageKey, md);
      } catch {
        // Ignore.
      }
      if (window.matchMedia('(max-width: 700px)').matches) {
        const sel = window.getSelection();
        const anchor = sel?.anchorNode;
        const targetEl = anchor?.nodeType === Node.ELEMENT_NODE ? anchor : anchor?.parentElement;
        targetEl?.scrollIntoView?.({ block: 'nearest' });
      }
    });
  }

  if (copyLinkBtn) {
    copyLinkBtn.addEventListener('click', async () => {
      const fullUrl = window.location.origin + (article.slug_url || '');
      try {
        if (navigator.clipboard?.writeText) {
          await navigator.clipboard.writeText(fullUrl);
        } else {
          const tmp = document.createElement('textarea');
          tmp.value = fullUrl;
          document.body.appendChild(tmp);
          tmp.select();
          document.execCommand('copy');
          tmp.remove();
        }
        toast(toastsCfg.link_copied);
      } catch {
        toast(toastsCfg.error);
      }
    });
  }

  if (moreBtnEl) {
    moreBtnEl.addEventListener('click', () => {
      isExpandedMobile = !isExpandedMobile;
      syncSeeMore();
    });
  }
  window.addEventListener('resize', syncSeeMore);

  renderView();
})();
