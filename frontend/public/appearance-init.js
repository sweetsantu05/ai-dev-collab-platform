// External bootstrap keeps the existing script-src 'self' policy intact.
try {
  const root = document.documentElement;
  root.dataset.theme = localStorage.getItem('devcollab-theme') === 'dark' ? 'dark' : 'light';
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', root.dataset.theme === 'dark' ? '#0c0e17' : '#f4f6fc');
  for (const key of ['transparency', 'motion']) root.dataset[key] = localStorage.getItem('devcollab-' + key) === 'reduced' ? 'reduced' : 'system';
} catch { /* Solid light fallback remains readable without local storage. */ }

// Only the marketing entry needs a preview hint. Private routes do not download it.
if (location.pathname === '/') {
  const preview = document.createElement('link');
  preview.rel = 'preload';
  preview.as = 'image';
  preview.href = '/showcase/overview-' + (document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light') + '.jpg';
  preview.setAttribute('fetchpriority', 'high');
  document.head.append(preview);
}
