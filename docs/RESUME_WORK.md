# Resume development
Branch feature/devcollab-initial-platform. Prior checkpoint 0b266c3. Recovered files now include the application.

Run from backend: uv sync --frozen; uv run alembic upgrade head; uv run pytest -q; uv run ruff check app tests migrations. Run from frontend: npm ci; npm run build. Start API on port 8000 and Vite on 5173, redirecting server logs to files to avoid blocked output pipes. Run CHROMIUM_PATH=/usr/bin/chromium npx playwright test.

Latest verified capabilities: registration, refresh rotation/replay rejection, logout, password reset single use, workspace authorization and invitation handling, project and issue persistence, comments, stale edit conflict, tenant boundaries, fixture repository browsing. 13 backend tests pass. SQLite migration roundtrip passes. Frontend production build passes.

Next acceptance gate: finish browser project workflow and add frontend unit tests, then test sprint completion and AI jobs against PostgreSQL/RabbitMQ. Persistent recovered collaboration and intelligence code needs broader tests. Docker and CI definitions require runtime verification. No external AI calls have been made.

Inspect git status and history first. Preserve existing changes. Use SPEC.md §55 priority order and docs/FEATURE_MATRIX.md. Do not reinitialize.

Subsequent verification: browser E2E now passes, as does frontend form retry test and backend sprint regression. Next implement and verify AI job lifecycle with an isolated session factory before enabling real broker validation.

Latest checkpoint adds tests/test_intel.py. Backend suite now has 16 passing tests. Demo AI job lifecycle and broker outage persistence are verified. Next priority is real PostgreSQL migration/concurrency tests and broker-backed worker execution, plus complete AI review results UI.
