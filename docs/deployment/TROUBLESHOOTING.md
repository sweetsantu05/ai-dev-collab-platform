# Troubleshooting

| Symptom | Inspect | Safe response |
|---|---|---|
| Web 502 after API replacement | API readiness and nginx upstream logs | Current proxy refreshes Docker DNS every five seconds; validate nginx config and confirm correct network before reloading |
| Missing newly implemented controls | Image build revision / loaded asset hash | Rebuild/recreate the frontend from current source; do not rewrite a working feature to match stale assets |
| Login works then every refresh fails | JWT key consistency, cookie origin/Secure/SameSite, request header | Use stable private key and exact frontend origin; never disable CSRF/CORS to hide the issue |
| 429 on repeated browser suites | Registration IP bucket (15 per five minutes) | Wait for bucket expiry or use a fresh isolated test stack; never weaken production limits |
| Vector capability unavailable | PostgreSQL extension/migration, EMBEDDING_PROVIDER | SQLite and disabled default are expected; use explicit demo overlay for tests |
| Review stays queued/running | SQL status/version, broker/worker/scheduler health | Run bounded recovery checks; do not mark a job complete because a message was enqueued |
| Redis outage | Cache logs and SQL dashboard result | SQL fallback should work; authentication rate limits remain durable SQL checks |
| Grafana datasource 403 in Cloud | Upstream status and managed network policy | Preserve proxy/trust settings; document blocker; scrape/config/provisioning are separate checks |
| Build certificate error | SSL_CERT_FILE/platform CA and trust overlay | Use BuildKit CA secret overlay; never disable TLS verification |
| Actions status fails but logs cannot download | Check annotations and step metadata | Browser reporter emits actionable annotations; log/artifact hosts may be blocked here |
| Data seems missing after Compose change | Project name, volume identity, WEB_PORT | Reconnect to the intended preserved project; never delete volumes as a troubleshooting shortcut |

Use request IDs, route templates and synthetic fixtures. Avoid printing whole environment files, mail capture, dumps or bearer headers. Port 8010/5174 are the current native Cloud development pair; ordinary local examples use 8000/5173. Follow supported preview guidance rather than exposing new public listeners.
