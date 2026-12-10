# Continue DevCollab AI

Use branch `feature/devcollab-initial-platform`. Preserve commits and uncommitted changes. Read AGENTS.md, this file, FEATURE_MATRIX.md and the latest DEVELOPMENT_PROGRESS.md entry. Read only relevant SPEC sections; section 55 defines milestone priority. Do not restart implementation.

## Current checkpoint

0a83c6b is the pushed board checkpoint after security 6a8ae4c. Current Origin/recovery/restore changes are pending commit. Its remote Actions run 48516818724 passed. Current security changes add HTTP bounds/safe errors/headers/logging, provider output checks, type correctness, job metrics, Redis outage checks and expanded pinned CI. Full backend currently 64 passed at the board checkpoint; eight targeted identity cases pass after the Origin change, 85% statement coverage; Ruff and mypy pass. Frontend five tests/build pass at prior checkpoint. Do not mark pending remote CI results verified.

## Runtime and exact commands

- Repository `/workspace/ai-dev-collab-platform`. Backend `.venv` and frontend `node_modules` exist.
- Native isolated API: 8010; Vite: 5174 with `API_PROXY_TARGET=http://127.0.0.1:8010`. API SQLite `/tmp/devcollab-security-e2e.sqlite`, private synthetic mail `/tmp/devcollab-security-mail`; logs `/tmp/devcollab-security-{api,web}.log`. Cloud host ports 8000–8002/8080 are reserved; do not start native listeners there.
- Original Compose project `devcollab`: preserve PostgreSQL/RabbitMQ volumes. Monitoring is on this project; Grafana localhost:3001. Acceptance project `devcollab-acceptance`: frontend localhost:18080, separate preserved volumes.
- Cloud build: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/cloud-build.yaml -f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml build migrate frontend`. BuildKit CA secret uses existing SSL_CERT_FILE; never disable trust/proxy policy.
- Acceptance start: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml up -d --wait`. Current image may need rebuild after edits. `test-mail.yaml` enables private synthetic mail only; never use for production.
- Backend: `uv run pytest -q --cov=app`; `uv run ruff check app tests migrations`; `uv run mypy app --ignore-missing-imports` (cwd backend).
- Frontend: `npm test`; `npm run build`; `TEST_MAIL_CAPTURE_DOCKER=1 TEST_COMPOSE_PROJECT=devcollab-acceptance TEST_VECTORS=1 E2E_BASE_URL=http://localhost:18080 CHROMIUM_PATH=/usr/bin/chromium npx playwright test --workers=2` (cwd frontend).
- Repeated browser suites on the same database can correctly hit registration's 15-per-5-minute IP limit. Use a fresh isolated test project or wait for the bucket boundary; never weaken production throttles. CI starts a fresh project.
- Runtime scripts: `docker compose exec -T backend python - < scripts/verify_transactions.py` (also verify_worker, verify_vectors, verify_tools, verify_reconciliation). For vectors use the demo overlay. Scripts create synthetic fixtures; they do not call paid AI.
- Workflow syntax: `docker run --rm -i rhysd/actionlint:1.7.7 - < .github/workflows/checks.yml`. Check actual `gh run list/view` after push.

## Next work

1. Finish security checkpoint: current rebuilt acceptance image contains command palette/tools; earlier combined run used a stale image. Nginx now uses Docker DNS refresh because backend recreation exposed stale upstream IP. All eight Docker cases now pass (28.6s). Finish staged redacted secret scan, review diff, commit/push. Expanded Actions 48522425399 passed backend/frontend/clean-stack/service stages but failed browser regression; logs/artifacts received managed 403. Reporter run 48523829004 exposed account recovery success-UI failure (8 other workflows pass); new response-status assertion and full mail-captured reset coverage are pending push. Repair actual failure and obtain a green expanded run.
2. Board pagination/relative ordering/rebalancing are now implemented and tested; board checkpoint is pushed. Recovery delivery remains external integration work. Preserve optimistic rollback and conflict handling.
3. Complete SPEC49–53 implementation-specific architecture/deployment/learning/interview docs and honest demo script. Technical docs are being added; no finished handbook claim yet.
4. Continue P1/P2 gaps from matrix; no OAuth, autonomous model tools, large async indexing, assistant streaming/version history or advanced analytics claims.

## Operational caveats

Prometheus authenticated scrape is up, config/alert validation and Grafana database/dashboard provisioning pass. Datasource requests get upstream 403 through managed networking here; do not bypass proxy restrictions. `scripts/verify_monitoring.py` intentionally fails until the datasource works. Python/npm production audits report no known vulnerabilities at this checkpoint; Bandit has one reviewed LOW false positive for token_type=bearer. No paid/external AI calls made. No original volumes may be deleted. Never print `.env`, tokens, mail contents or provider responses.
