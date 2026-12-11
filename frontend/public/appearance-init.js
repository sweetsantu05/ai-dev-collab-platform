// External bootstrap keeps the existing script-src 'self' policy intact.
try {
  const root = document.documentElement;
  root.dataset.theme = localStorage.getItem('devcollab-theme') === 'dark' ? 'dark' : 'light';
  for (const key of ['transparency', 'motion']) root.dataset[key] = localStorage.getItem('devcollab-' + key) === 'reduced' ? 'reduced' : 'system';
} catch { /* Solid light fallback remains readable without local storage. */ }
