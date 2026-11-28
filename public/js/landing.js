// Landing page: dynamically fetch /api/stats with loading, empty, and error states.
(() => {
  const container = $('#landing-stats-state');
  if (!container) return;

  const ringEl = $('[data-ring]', container);
  const ringVal = $('[data-ring-value]', container);
  const emptyMsg = container.dataset.empty || '';
  const errorMsg = container.dataset.error || '';

  function setRing(score) {
    if (!ringEl || !ringVal) return;
    const pct = score === null || score === undefined ? 0 : Math.max(0, Math.min(100, Number(score)));
    ringEl.style.setProperty('--pct', String(pct));
    ringVal.textContent = score === null || score === undefined ? '-' : String(score);
  }

  async function loadStats() {
    container.setAttribute('aria-busy', 'true');
    try {
      const stats = await api('/api/stats');
      if (stats.average_score === null || stats.average_score === undefined) {
        setRing(null);
        container.title = emptyMsg;
      } else {
        setRing(stats.average_score);
      }
    } catch {
      setRing(null);
      container.title = errorMsg;
    } finally {
      container.removeAttribute('aria-busy');
    }
  }

  loadStats();
})();
