// @vitest-environment node
import { afterEach, expect, test, vi } from 'vitest';
import { onRequest } from '../functions/api/[[path]].js';

afterEach(() => vi.unstubAllGlobals());

const env = { API_ORIGIN: 'https://demo.onrender.com' };
const request = () => new Request('https://demo.pages.dev/api/v1/health/ready?x=1', {
  headers: { cookie: 'demo=value' },
});

test('Pages proxy keeps the fixed HTTPS host, path, cookie and no-store response', async () => {
  const fetch = vi.fn(async () => new Response('{"status":"ready"}', {
    status: 200,
    headers: { 'set-cookie': 'demo=value; Secure; HttpOnly; Path=/api/v1/auth' },
  }));
  vi.stubGlobal('fetch', fetch);
  const response = await onRequest({ request: request(), env });
  expect(fetch.mock.calls[0][0].url).toBe('https://demo.onrender.com/api/v1/health/ready?x=1');
  expect(fetch.mock.calls[0][0].headers.get('cookie')).toBe('demo=value');
  expect(response.headers.get('set-cookie')).toContain('HttpOnly');
  expect(response.headers.get('cache-control')).toBe('no-store');
});

test('Pages proxy rejects unsafe hosts and bounds an upstream cold start', async () => {
  for (const unsafe of ['http://demo.onrender.com', 'https://evil.example.org']) {
    expect((await onRequest({ request: request(), env: { API_ORIGIN: unsafe } })).status).toBe(503);
  }
  vi.stubGlobal('fetch', vi.fn(async () => { throw new Error('synthetic outage'); }));
  const response = await onRequest({ request: request(), env });
  expect(response.status).toBe(503);
  expect(response.headers.get('retry-after')).toBe('20');
  expect((await response.json()).detail).toMatch(/waking/);
});
