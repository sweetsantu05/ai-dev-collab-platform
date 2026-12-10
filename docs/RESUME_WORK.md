# Continue DevCollab AI

Use branch `feature/devcollab-initial-platform`. Preserve commits and uncommitted changes. Read AGENTS.md, this file, FEATURE_MATRIX.md and the latest DEVELOPMENT_PROGRESS.md entry. Read only relevant SPEC sections; section 55 defines milestone priority. Do not restart implementation.

## Current checkpoint

d276c2a is pushed after board 0a83c6b and security 6a8ae4c. History is preserved. Backend 65 tests, Ruff/mypy and frontend production build pass. Five frontend tests passed at the board checkpoint. Eight all-enabled Docker browser workflows passed before pagination; current targeted planning/pagination/recovery/collaboration browser checks pass. Actual PostgreSQL issue allocation/CAS/rollback/tenant and move races, broker/worker, vectors, tools, Redis outage, scheduler and logical restore smokes pass. No paid AI calls.

Remote expanded Actions 48523829004 passed native/clean-stack/service checks and eight browser workflows; account recovery success UI failed. Artifact/log downloads received managed network403. New d276c2a run adds direct recovery response assertions and full private-mail reset/sign-in/reuse coverage, plus guarded backup rehearsal. Inspect its status/check annotations; do not mark CI green from local success.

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

1. Inspect d276c2a Actions and account annotations. Resolve the browser recovery failure and obtain a fully green expanded run; preserve gates. Document actual status.
2. Continue useful independent P1 work: knowledge project association/author metadata/version history; assistant retry idempotency/streaming; large asynchronous indexing and GitHub OAuth remain substantial gaps. Read only relevant SPEC sections (25/22/23/19) and current code.
3. Complete remaining P0 acceptance edges (ownership/session races, current worker OS-kill/reconnect failure checks) and full regression at major checkpoints. Never weaken permissions/throttles to pass tests.
4. Keep matrix/progress/results accurate, update this file after commits and push verified checkpoints. A focused learning/interview handbook now exists; do not regenerate it. A final audit/report/draft PR remains work, not release certification.

## Operational caveats

Prometheus authenticated scrape is up, config/alert validation and Grafana database/dashboard provisioning pass. Datasource requests get upstream 403 through managed networking here; do not bypass proxy restrictions. `scripts/verify_monitoring.py` intentionally fails until the datasource works. Python/npm production audits report no known vulnerabilities at this checkpoint; Bandit has one reviewed LOW false positive for token_type=bearer. No paid/external AI calls made. No original volumes may be deleted. Never print `.env`, tokens, mail contents or provider responses.
