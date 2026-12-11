# Continue DevCollab AI

Use branch `feature/devcollab-initial-platform`. Preserve commits and uncommitted changes. Read AGENTS.md, this file, FEATURE_MATRIX.md and the latest DEVELOPMENT_PROGRESS.md entry. Read only relevant SPEC sections; section 55 defines milestone priority. Do not restart implementation.

## Current checkpoint

Latest verified pushed implementation checkpoint: **38a5249** (private authorization), green Actions48752164118; reconnect c0532b2 is also green in Actions48750541903; preceding assistant checkpoint1efb905 and documentation b9a3eca are also green. Recovery confirmed its remote SHA and green Actions run **48732800786** (backend, frontend and integration). The browser-regression step passed; collection at that SHA contains14 workflows with mail/vector prerequisites enabled by CI. Raw Actions log downloads are blocked by managed-network403, so this evidence is job/step metadata plus suite collection, not a newly downloaded count log. Earlier31a364d/f9ce5b5/5f60166/de3a3fb history is preserved.

Assistant idempotency, genuine demo/configurable streaming, private request recovery, data erasure and renewed external-processing consent are already implemented. Do not regenerate them. Saved evidence:83 backend tests, Ruff/mypy, six frontend tests/build, PostgreSQL request/stream/erasure races, previous full14 Docker browsers and four targeted recovery cases. No paid calls.

Environment restart restored only initial checkout; no uncommitted edits existed. Recovered1efb905 using fetch/switch without resetting history. Old local services, logs and volumes are not available on this replacement machine; do not assume they run. Dependencies are restored locally using writable /tmp caches. Fresh test results are recorded in DEVELOPMENT_PROGRESS.md.

## Runtime and exact commands

- Repository `/workspace/ai-dev-collab-platform`. Backend `.venv` and frontend `node_modules` have been restored. Use UV_CACHE_DIR=/tmp/devcollab-uv-cache and npm_config_cache=/tmp/devcollab-npm-cache where needed.
- Prior native isolated API (not currently running): 8010; Vite: 5174 with `API_PROXY_TARGET=http://127.0.0.1:8010`. API SQLite `/tmp/devcollab-security-e2e.sqlite`, private synthetic mail `/tmp/devcollab-security-mail`; logs `/tmp/devcollab-security-{api,web}.log`. Cloud host ports 8000–8002/8080 are reserved; do not start native listeners there.
- Original Compose project `devcollab`: preserve PostgreSQL/RabbitMQ volumes. Monitoring is on this project; Grafana localhost:3001. Acceptance project `devcollab-acceptance`: frontend localhost:18080, separate preserved volumes.
- Cloud build: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/cloud-build.yaml -f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml build migrate frontend`. BuildKit CA secret uses existing SSL_CERT_FILE; never disable trust/proxy policy.
- Acceptance start: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml up -d --wait`. Current image may need rebuild after edits. `test-mail.yaml` enables private synthetic mail only; never use for production.
- Backend: `uv run pytest -q --cov=app`; `uv run ruff check app tests migrations`; `uv run mypy app --ignore-missing-imports` (cwd backend).
- Frontend: `npm test`; `npm run build`; `TEST_MAIL_CAPTURE_DOCKER=1 TEST_COMPOSE_PROJECT=devcollab-acceptance TEST_VECTORS=1 E2E_BASE_URL=http://localhost:18080 CHROMIUM_PATH=/usr/bin/chromium npx playwright test --workers=2` (cwd frontend).
- Repeated browser suites on the same database can correctly hit registration's 15-per-5-minute IP limit. Use a fresh isolated test project or wait for the bucket boundary; never weaken production throttles. CI starts a fresh project.
- Runtime scripts: `docker compose exec -T backend python - < scripts/verify_transactions.py` (also verify_worker, verify_vectors, verify_tools, verify_reconciliation). For vectors use the demo overlay. Scripts create synthetic fixtures; they do not call paid AI.
- Workflow syntax: `docker run --rm -i rhysd/actionlint:1.7.7 - < .github/workflows/checks.yml`. Check actual `gh run list/view` after push.

## Next work

1. Check the next follow-up checkpoint CI; latest pushed1efb905 run48732800786 is fully green. Durable requests/streaming are implemented and locally verified. New endpoints live under /workspaces/{workspace}/assistant/requests; old /intel/ask is retained for legacy compatibility and does not provide the new key-based contract. The React assistant uses the new endpoints.
2. SPEC_AUDIT.md now covers all25 milestone requirement groups using the requested statuses. Fine-grained sentence-level acceptance remains incomplete. Sprint browser/progress and actual dedicated worker SIGKILL recovery now pass. Continue remaining reconnect/permission/failure acceptance, then private channels/events, async indexing and retention/analytics.
3. Complete remaining P0 acceptance edges (ownership/session races now pass; dedicated worker OS-kill now passes; broader reconnect/failure checks remain) and full regression at major checkpoints. Never weaken permissions/throttles to pass tests.
4. Keep matrix/progress/results accurate, update this file after commits and push verified checkpoints. A focused learning/interview handbook now exists; do not regenerate it. A final audit/report/draft PR remains work, not release certification.

## Operational caveats

Prometheus authenticated scrape is up, config/alert validation and Grafana database/dashboard provisioning pass. Datasource requests get upstream 403 through managed networking here; do not bypass proxy restrictions. `scripts/verify_monitoring.py` intentionally fails until the datasource works. Python/npm production audits report no known vulnerabilities at this checkpoint; Bandit has one reviewed LOW false positive for token_type=bearer. No paid/external AI calls made. No original volumes may be deleted. Never print `.env`, tokens, mail contents or provider responses.

## Exact continuation

Prior environment used acceptance Docker18080 through migration110. This replacement environment needs fresh service initialization; no local running-stack or preserved-volume claim is made. Native8010/5174 are not running.

1. Current follow-up adds migration130/channel read cursors and locked current-membership revalidation. Preserve it if still uncommitted. Full91 backend tests, Ruff/mypy, ten frontend tests/build and actual PG grants/revocation/read-cursor/workspace-removal races pass. All14 current rebuilt Docker browser workflows pass(45.8s). Commit/push if needed and check that checkpoint's CI. Do not repeat assistant/private-channel implementation. Next implement notification event completeness and durable asynchronous indexing; audit outstanding P0 failure/permission cases.
2. Continue outstanding P0 failure/permission acceptance, then P1 private-channel ACLs/read cursors, notification completeness and durable asynchronous indexing. See SPEC_AUDIT.md for all25 groups; it is conservative and not complete sentence-level release certification.
3. Assistant code copy/highlighting, retention scheduling/load budgets, analytics/exports, full accessibility/manual QA and production rehearsal remain incomplete. Do not repeat working implementations or claim the application complete.
4. Keep progress/matrix/results and this current checkpoint section synchronized. No open PR existed at last check; an authorized draft PR may be created for review, never merged automatically.

Current runtime: fresh acceptance stack18080 is healthy through migration130. Replacement checkout permissions required chmod755 infrastructure/postgres and644 its SQL/Nginx config; secrets remain private. No original environment volumes were available to delete.
