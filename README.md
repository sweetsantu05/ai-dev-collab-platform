# DevCollab AI
Build together. Ship smarter.

Development checkpoint for a FastAPI, SQLAlchemy and React collaboration application. Register an account, create a workspace and project, create and assign issues, add comments and move tasks through the board. The browser uses short-lived access tokens in memory and an HttpOnly refresh cookie. Backend membership checks enforce workspace boundaries.

## Local development
Requires Python 3.12+, uv, Node.js 24 and npm.

From backend, run:
```sh
uv sync --frozen
uv run alembic upgrade head
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```
From frontend, run:
```sh
npm ci
npm run dev
```
Frontend runs on port 5173. API documentation is at port 8000 under /docs. Local development defaults to SQLite. PostgreSQL and broker infrastructure definitions are in compose.yaml, with full stack verification pending. Use scripts/init_env.py to generate local configuration. Keep .env private.

## Verification
From backend run `uv run pytest -q` and `uv run ruff check app tests migrations`.
From frontend run `npm run build` and `CHROMIUM_PATH=/usr/bin/chromium npx playwright test` on Linux with Chromium installed. Omit CHROMIUM_PATH when using Playwright's installed browser.

AI mode defaults to a labeled deterministic demonstration provider. External provider, background-worker, collaboration and repository intelligence code require further integration verification. No paid provider calls are needed for development.

This application is under development with AI assistance. SPEC.md records the full requirements. Consult docs/FEATURE_MATRIX.md and docs/RESUME_WORK.md for current acceptance status. Production deployment requires additional security and infrastructure verification.
