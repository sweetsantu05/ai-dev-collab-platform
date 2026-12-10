# Resume development
Branch feature/devcollab-initial-platform, based on 72b5686 and prior preserved commits. Inspect git status/history and AGENTS.md, FEATURE_MATRIX.md, DEVELOPMENT_PROGRESS.md before editing.

Latest verification: 20 backend tests and Ruff pass. Frontend unit test/build pass from previous checkpoint. Fresh Compose project devcollab-acceptance starts healthy with new volumes, migrated PostgreSQL, Redis, RabbitMQ, backend, worker and frontend on 18080. Chromium E2E against that stack passes (9.2s). scripts/verify_transactions.py passed real PostgreSQL races, rollback and isolation against original devcollab stack. Actionlint 1.7.7 passes workflow syntax/static checks; remote Actions outcomes unverified.

Commands:
- backend: uv sync --frozen; uv run pytest -q; uv run ruff check app tests migrations.
- frontend: npm ci; npm test; npm run build.
- Cloud trusted build: docker compose -f compose.yaml -f infrastructure/cloud-build.yaml build migrate frontend. SSL_CERT_FILE references platform CA.
- Existing stack: docker compose up -d --wait.
- Transaction check: docker compose exec -T backend python - < scripts/verify_transactions.py.
- Worker check: docker compose exec -T backend python - < scripts/verify_worker.py.
- Browser: E2E_BASE_URL=http://localhost:18080 CHROMIUM_PATH=/usr/bin/chromium npx playwright test (cwd frontend).
- Workflow lint: docker run --rm -i rhysd/actionlint:1.7.7 - < .github/workflows/checks.yml.

Two stacks exist; preserve their volumes. For a fresh independent project, build with the CA overlay and explicit project name, set WEB_PORT to an unused local port and use up -d --wait. Previous startup used a locally tagged frontend image, followed by --no-build, to reuse its verified build.

Next: complete P0 account recovery/security UI, role management tests, board ordering and remaining filters; extend socket tenant/revocation/reconnection tests, persistent notification tests, then assistant/knowledge frontend. Keyword retrieval backend exists; embeddings/pgvector retrieval remains absent. See matrix for partial acceptance. No paid AI calls.

Subsequent checkpoint: frontend Recovery.tsx adds forgot/reset/verify forms. Three frontend tests and production build pass. Five collaboration tests pass, including workspace mismatch and revoked sessions. Next test recovery browser navigation end-to-end, current-session revocation during a socket, notification persistence and permissions. Continue remaining P0 profile/password/session UI and board-ordering coverage before considering full acceptance.

Current continuation adds AccountSecurity.tsx and MemberControls.tsx. Identity tests (7) and role matrix tests (6) pass. Account browser scenario in frontend/e2e/account.spec.ts uses isolated native API 8002 / Vite 5174 with API_PROXY_TARGET. Logs /tmp/devcollab-security-{api,web}.log; database /tmp/devcollab-security-e2e.sqlite; local mail capture /tmp/devcollab-security-mail. Tokens are private synthetic test data. Retest account browser flow after recovery navigation remount fix, then project editing/archive/order and filters.

Planning checkpoint adds ProjectSettings.tsx, issue archive and detail metadata, type/label/assignee filters, keyboard earlier/later ordering with stored positions. Full backend suite 30 passed, Ruff passed; account browser scenario passed 10.7s and updated planning/rollback/order browser passed 8.1s. Production build passes. Remaining Phase 1 includes Redis cache invalidation and job retry/cancel/crash recovery; board pagination and precision exhaustion need further work. Run current native browser tests at 5174. Project archive is read-only and retains active work/history.

Review retry checkpoint adds POST /intel/reviews/{id}/retry with version and optional external consent, plus UI retry/cancel. Worker close_job is fenced by version to reject late results from cancelled attempts. Targeted intel regression tests include the old-worker/new-attempt race. Remaining Phase 1: Redis cache/outage and automatic worker reconciliation, then collaboration/notifications acceptance.

Cache/collaboration additions: app/cache.py caches dashboard reads by committed activity revision, tenant/user/filter. scripts/verify_cache.py passed against real Redis, and worker smoke passed after rebuild. Collaboration suite now 7 tests including live membership revocation and notification/idempotency boundaries. Two-user browser test passed (11.8s) with TEST_MAIL_CAPTURE_DIR=/tmp/devcollab-security-mail E2E_BASE_URL=http://localhost:5174 CHROMIUM_PATH=/usr/bin/chromium npx playwright test e2e/collaboration.spec.ts (cwd frontend). Four frontend tests and build pass. Remaining Phase 1 automatic crash reconciliation is still incomplete; expiry plus explicit retry is available. Next add bounded job reconciliation and actual lost-worker recovery tests, then GitHub/indexing and assistant/knowledge connected UI. No real paid calls.

Scheduled recovery now exists: migration 060_review_recovery; Compose scheduler uses Celery beat every 60s. Stale jobs after 3 minutes are redispatched with version fencing; automatic budget is 3, then explicit retry resets it. Run docker compose exec -T backend python - < scripts/verify_reconciliation.py to seed abandoned synthetic state and observe scheduled broker/worker recovery (up to 90s). This smoke passed. OS-kill behavior remains unverified.

KnowledgeAssistant.tsx now connects document CRUD/archive, Markdown previews, assistant conversations/history/delete and source excerpts. tests/test_knowledge.py covers version conflict, grounding and private thread authorization. Browser knowledge flow passed (6s); frontend tests 5 pass/build passes with lazy knowledge chunk. Native API remains the isolated pre-reconciliation process; restart it with migration 060 applied before browser retry/reconcile controls. Next Phase 3: safe repository snapshot ingestion UI, source cleanup on disconnect, embeddings/pgvector; then controlled tools and remaining visual/ops documentation.

Repository indexing now connected through POST /workspaces/{workspace}/github/{connection}/index {branch}. Fixture and bounded public snapshots support keyword search, commit/path/line citations and disconnect cleanup. Public source acquisition is mocked in tests; no live external source was fetched during this checkpoint. Browser repository flow passed 6s. Next prioritize configured embeddings/actual pgvector retrieval and secure GitHub credentials/OAuth/webhooks, then controlled tools and remaining operations/learning work.
