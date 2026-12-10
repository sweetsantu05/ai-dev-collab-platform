# Windows local setup

Install Git, Docker Desktop using its WSL2 Linux-container backend, Python 3.12+, uv and Node.js 24. Ensure Docker Desktop is running and `docker compose version` works in PowerShell. Prefer a normal user-owned checkout rather than a synchronized or protected system folder.

```powershell
git clone https://github.com/sweetsantu05/ai-dev-collab-platform.git
Set-Location ai-dev-collab-platform
git switch feature/devcollab-initial-platform
py -3.12 scripts/init_env.py
docker compose up -d --build --wait
```

Open localhost:8080. The generated `.env` contains private development credentials. Do not paste it into support requests. To choose a different port in PowerShell, use `$env:WEB_PORT="18080"` before Compose commands. Keep the same setting for subsequent invocations.

For native work: `Set-Location backend`, `uv sync --frozen`, `uv run alembic upgrade head`, `uv run uvicorn app.main:app --port 8000`. In a second terminal, enter frontend, `npm ci`, `npm run dev`. Native SQLite cannot replace PostgreSQL/vector acceptance. Root `.env` is a Compose input; configure native environment variables explicitly. Set `API_PROXY_TARGET` when the API port changes.

Tests: backend `uv run pytest -q`, `uv run ruff check app tests migrations`, `uv run mypy app --ignore-missing-imports`; frontend `npm test`, `npm run build`, `npx playwright install chromium`, `npx playwright test`. Configure E2E_BASE_URL to the actual running frontend. Omit the Linux-only CHROMIUM_PATH setting when using Playwright's installed browser.

The shell outage script is intended for Linux/WSL, not native PowerShell. Python verification scripts can run through Compose; shell redirection examples in the Linux guide may need WSL/Git Bash. Use LF line endings for shell scripts. Never resolve permission or port errors by deleting database volumes. `docker compose down` preserves volumes; `down -v` destroys them.
