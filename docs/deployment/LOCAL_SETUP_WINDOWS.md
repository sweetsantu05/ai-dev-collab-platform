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

For an existing checkout, run these commands from its root:

```powershell
git status --short --branch
git fetch origin
git switch feature/devcollab-initial-platform
git pull --ff-only origin feature/devcollab-initial-platform
py -3.12 scripts/init_env.py
docker compose up -d --build --wait
Invoke-RestMethod http://localhost:8080/api/v1/health/ready
```

Substitute your configured port in the health URL. If the port is occupied, set `$env:WEB_PORT = "18080"` for this session and re-run Compose. If `docker compose version` succeeds but the engine is unavailable, start Docker Desktop and confirm Linux containers and the WSL2 backend are active.

For native work, enter `backend` and run the Python modules through uv.

```powershell
uv sync --frozen
uv run python -m alembic upgrade head
uv run python -m uvicorn app.main:app --port 8000
```

If the generated console launchers are unavailable, the existing project interpreter can run the modules directly after synchronization.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

If your organization allows the Python-installed uv package but blocks its standalone launcher, use `py -3.12 -m uv sync --frozen`. If policy blocks the interpreter or uv itself, use the Docker workflow or your organization's approved tooling. In a second terminal, enter `frontend` and run `npm.cmd ci` then `npm.cmd run dev`. If npm reports a locked dependency file, stop the dev server or watcher using that checkout before retrying. Native SQLite covers local development. PostgreSQL and vector checks run in Compose. Root `.env` configures Compose, so set native environment variables explicitly. Set `API_PROXY_TARGET` when the API port changes.

The API readiness endpoint requires the Alembic revision shipped with the running code. A 503 from readiness with liveness still at 200 can indicate a pending migration or an unavailable database. Confirm the native `DATABASE_URL` in the same terminal as Alembic and Uvicorn.

Tests: backend `uv run pytest -q`, `uv run ruff check app tests migrations`, `uv run mypy app --ignore-missing-imports`; frontend `npm test`, `npm run build`, `npx playwright install chromium`, `npx playwright test`. Configure E2E_BASE_URL to the actual running frontend. Omit the Linux-only CHROMIUM_PATH setting when using Playwright's installed browser.

The shell outage script is intended for Linux/WSL, not native PowerShell. Python verification scripts can run through Compose; shell redirection examples in the Linux guide may need WSL/Git Bash. Use LF line endings for shell scripts. Never resolve permission or port errors by deleting database volumes. `docker compose down` preserves volumes; `down -v` destroys them.
