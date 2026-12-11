# Continue DevCollab AI

Use branch `feature/devcollab-initial-platform`. Preserve commits and uncommitted changes. Read AGENTS.md, this file, FEATURE_MATRIX.md and the latest DEVELOPMENT_PROGRESS.md entry. Read only relevant SPEC sections; section 55 defines milestone priority. Do not restart implementation.

## Current checkpoint

Latest verified pushed implementation checkpoint:31a364d; original starting checkpoint de3a3fb (branch feature/devcollab-initial-platform). Git history and clean working tree confirmed. Recorded local evidence: 69 backend tests, Ruff/mypy, five frontend tests, production build, all nine Docker browser workflows, actual PostgreSQL concurrency and isolated logical backup/restore passed. Remote Actions run48539612907 at de3a3fb is confirmed green for backend/frontend/integration, resolving the prior recovery-navigation test failure. Earlier failed runs remain historical evidence.

Current work adds durable streaming assistant requests and migration110_assistant_requests. 75 backend tests, Ruff/mypy, five frontend tests/build, PostgreSQL stream race and full10-case Docker browser run plus targeted lost-response case pass. No paid AI calls.
Architecture/API/security/test/deployment/learning/interview docs and README are added in the current documentation checkpoint. They describe actual symbols/limitations, not completed production acceptance.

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

1. Assistant checkpoint31a364d remote run48725336680 is fully green. Inspect the next audit/review checkpoint after push. Durable requests/streaming are implemented and locally verified. New endpoints live under /workspaces/{workspace}/assistant/requests; old /intel/ask is retained for legacy compatibility and does not provide the new key-based contract. The React assistant uses the new endpoints.
2. SPEC_AUDIT.md now covers all25 milestone requirement groups using the requested statuses. Fine-grained sentence-level acceptance remains incomplete. Sprint browser/progress and actual dedicated worker SIGKILL recovery now pass. Continue remaining reconnect/permission/failure acceptance, then private channels/events, async indexing and retention/analytics.
3. Complete remaining P0 acceptance edges (ownership/session races now pass; dedicated worker OS-kill now passes; broader reconnect/failure checks remain) and full regression at major checkpoints. Never weaken permissions/throttles to pass tests.
4. Keep matrix/progress/results accurate, update this file after commits and push verified checkpoints. A focused learning/interview handbook now exists; do not regenerate it. A final audit/report/draft PR remains work, not release certification.

## Operational caveats

Prometheus authenticated scrape is up, config/alert validation and Grafana database/dashboard provisioning pass. Datasource requests get upstream 403 through managed networking here; do not bypass proxy restrictions. `scripts/verify_monitoring.py` intentionally fails until the datasource works. Python/npm production audits report no known vulnerabilities at this checkpoint; Bandit has one reviewed LOW false positive for token_type=bearer. No paid/external AI calls made. No original volumes may be deleted. Never print `.env`, tokens, mail contents or provider responses.

Current knowledge checkpoint adds migration100_knowledge_revisions. Native API8010 is migrated/restarted; acceptance stack18080 has migrated PostgreSQL/current images. Original devcollab stack is preserved and may still be at090; rebuild/migrate before using new endpoints there. History is read-only, archive retains it and RAG reads current nonarchived content only. Legacy upgrade preserves only the current stored version.

Current P0 checkpoint adds scripts/verify_worker_termination.py (requires isolated APP_ENV=test backend; normal worker+beat running), sprint progress UI/E2E, and version-fenced review cancel commands. Run the dedicated worker smoke via docker compose exec -T backend python - < scripts/verify_worker_termination.py; it can take95s and must not be run on production. Full75 backend/six frontend/build/type/lint checks and targeted sprint browser pass. Inspect next remote CI after push.
