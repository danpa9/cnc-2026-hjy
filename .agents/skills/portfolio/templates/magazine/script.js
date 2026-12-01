// 밝은 화면 / 어두운 화면 전환 (선택한 값은 브라우저에 저장됩니다)
(() => {
  const root = document.documentElement;
  const key = 'portfolio-mode';
  const fallback = getComputedStyle(root).getPropertyValue('--default-mode').trim() || 'light';
  try {
    const saved = localStorage.getItem(key);
    if (saved) root.dataset.mode = saved;
  } catch (e) {}
  const button = document.querySelector('[data-mode-toggle]');
  if (!button) return;
  button.addEventListener('click', () => {
    const now = root.dataset.mode || fallback;
    const next = now === 'dark' ? 'light' : 'dark';
    root.dataset.mode = next;
    try { localStorage.setItem(key, next); } catch (e) {}
  });
})();
