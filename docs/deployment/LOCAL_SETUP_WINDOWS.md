# Windows local setup

Use Windows 11 with an approved Python 3.12–3.14 interpreter, Git, uv, Node.js 24 and npm. Docker Desktop and WSL2 are required only for full infrastructure. A user-owned checkout avoids protected or synchronized folder locks. Verify availability with `py -3.12 scripts\doctor.py --mode native` and `docker compose version` only when using Docker.

```powershell
git clone https://github.com/sweetsantu05/ai-dev-collab-platform.git
Set-Location ai-dev-collab-platform
py -3.12 scripts\doctor.py --mode native
.\scripts\start.ps1 -Mode Native -Install
```

The launcher checks versions, installs from existing locks when `-Install` is explicit, creates `.env.native` only if missing, backs up existing SQLite before pending migrations, runs Alembic and waits for API/Vite health. Open `http://127.0.0.1:5173/`. For custom ports: `.\scripts\start.ps1 -Mode Native -FrontendPort 5174 -BackendPort 8001`. It remains in the foreground. Ctrl+C stops it. In another PowerShell terminal use `.\scripts\status.ps1`, `.\scripts\stop.ps1` or `.\scripts\restart.ps1`. To generate synthetic demo content, add `-SeedDemo`.

If PowerShell script policy blocks `.ps1`, use `py -3.12 scripts\dev.py --mode native --install`. Do not change system-wide execution policy or bypass organizational application control. Python module commands are the safe alternative to blocked generated console launchers: from `backend`, `uv run python -m alembic upgrade head` and `uv run python -m uvicorn app.main:app`. Use `npm.cmd` for npm in PowerShell. The launcher uses module entry points itself.

For full infrastructure start Docker Desktop with a working Linux-container engine, then run `.\scripts\start.ps1 -Mode Docker`. Check `docker compose version` and `docker info` separately; a Compose command can exist while the engine is stopped. Use `-FrontendPort 8081` for a port conflict. Docker data volumes are preserved by `.\scripts\stop.ps1 -Mode Docker`. Never use `docker compose down -v` for ordinary troubleshooting.

For an existing checkout, inspect `git status --short --branch`, fetch, then fast-forward your intended branch with `git pull --ff-only origin <branch>`. Preserve private `.env.native`, `.env` and databases. The [quick start](QUICK_START.md), [dependency recovery](DEPENDENCY_RECOVERY.md), [database recovery](DATABASE_RECOVERY.md) and [troubleshooting](TROUBLESHOOTING.md) provide the update and repair sequence. Windows hosted CI evidence is recorded in [the Windows smoke contract](../testing/WINDOWS_NATIVE_CI.md); it does not test your physical laptop or organizational controls.
