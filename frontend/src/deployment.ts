export const portfolioDemo = import.meta.env.VITE_PORTFOLIO_DEMO === 'true';

export function liveUrl(path: string): URL {
  // Pages proxies REST under /api. WebSockets go directly to the fixed Render origin.
  const base = import.meta.env.VITE_WS_ORIGIN || location.origin;
  const url = new URL(path, base);
  if (!['http:', 'https:', 'ws:', 'wss:'].includes(url.protocol) ||
      (portfolioDemo && !['https:', 'wss:'].includes(url.protocol))) {
    throw new Error('Invalid WebSocket origin');
  }
  if (url.protocol === 'https:') url.protocol = 'wss:';
  if (url.protocol === 'http:') url.protocol = 'ws:';
  return url;
}
