// Pipeline insights page: remember current article ID for rail navigation.
(() => {
  const root = $('#insights-root');
  if (!root) return;
  rememberArticleId(root.dataset.id);
})();
