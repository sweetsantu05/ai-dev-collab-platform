# Native development startup

From the repository root, install Python 3.12–3.14, uv, Node.js 24 and npm. Run `python scripts/doctor.py --mode native` for a read-only preflight. The first run can install locked project dependencies explicitly:

```powershell
.\scripts\start.ps1 -Mode Native -Install
```

Subsequent runs use `.\scripts\start.ps1` or `python scripts/dev.py --mode native`. On Linux or macOS, `sh scripts/start.sh --mode native` calls the same Python entry point. The Python command is the approved alternative when local PowerShell script execution is restricted. It does not alter execution policy. The launcher stays in the foreground; press Ctrl+C to stop its API and frontend processes. The web UI defaults to `http://127.0.0.1:5173/`, and the API readiness endpoint to `http://127.0.0.1:8000/health/ready`. Use `-FrontendPort 5174 -BackendPort 8001` on PowerShell or `--frontend-port 5174 --backend-port 8001` on Python for conflicts.

The launcher creates a private ignored `.env.native` only when missing. It loads that file into child processes, giving existing shell variables precedence. It checks both ports, locked dependencies and a persistent JWT key. It backs up an existing SQLite database through SQLite's online backup API, including committed WAL content, before running Alembic. A failed backup or migration stops startup and preserves data. It then waits for the backend's database readiness and the Vite page. Logs are under ignored `.devcollab/logs/` and rotate at 2 MiB. Backend access logs are disabled to keep request paths and query parameters out of developer logs.

Native mode uses SQLite, demo AI, keyword retrieval and local in-process background tasks. PostgreSQL, pgvector vectors, Redis caching and durable Celery jobs require the full stack. Live GitHub and AI integrations require explicit credentials and their normal authorization checks. See [configuration profiles](CONFIGURATION_PROFILES.md). This workflow was exercised on Linux Cloud using a temporary SQLite database and alternate ports. Windows PowerShell execution is pending Windows CI and is not claimed as verified on a physical laptop.
