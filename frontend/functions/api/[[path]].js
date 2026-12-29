// Same-origin REST proxy for Cloudflare Pages. The fixed target is configured
// in Pages as API_ORIGIN; visitors cannot choose a target host.
export async function onRequest({ request, env }) {
  let origin;
  try {
    origin = new URL(env.API_ORIGIN);
  } catch {
    return new Response('Portfolio API is not configured', { status: 503 });
  }
  if (origin.protocol !== 'https:' || !origin.hostname.endsWith('.onrender.com') ||
      origin.username || origin.password || origin.port ||
      origin.pathname !== '/' || origin.search || origin.hash) {
    return new Response('Portfolio API is not configured', { status: 503 });
  }
  const incoming = new URL(request.url);
  if (!incoming.pathname.startsWith('/api/v1/')) {
    return new Response('Not found', { status: 404 });
  }
  if (request.headers.has('upgrade')) {
    return new Response('WebSocket uses the configured direct WSS origin', { status: 426 });
  }
  const target = new URL(incoming.pathname + incoming.search, origin);
  const forwarded = new Request(target, request);
  for (const name of ['host', 'x-forwarded-host', 'x-forwarded-proto', 'x-forwarded-for']) {
    forwarded.headers.delete(name);
  }
  try {
    const upstream = await fetch(forwarded, { redirect: 'manual' });
    const response = new Response(upstream.body, upstream);
    response.headers.set('Cache-Control', 'no-store');
    return response;
  } catch {
    return new Response(JSON.stringify({ detail: 'Demo API is waking. Retry in about 20 seconds.' }), {
      status: 503,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store',
                 'Retry-After': '20' },
    });
  }
}
