# Developer experience and DevOps handbook

This guide explains the tools that start the existing DevCollab application. The [quick start](../deployment/QUICK_START.md) gives commands; the [mode matrix](../deployment/DEVELOPMENT_CAPABILITIES.md) states what each mode can do. Examples use synthetic development data. A hosted Windows runner tests a defined path, not an individual laptop.

| Concept | Plain explanation and DevCollab use | Source and practical example | Common mistake |
|---|---|---|---|
| Virtual environment | A project-local Python install keeps dependencies separate. Backend packages live in `backend/.venv`. | `backend/pyproject.toml`, `backend/uv.lock`; run `cd backend && uv sync --frozen`. | Installing globally, then running a different interpreter. |
| Lockfile | A recorded dependency graph makes installs repeatable. uv and npm locks are checked in. | `backend/uv.lock`, `frontend/package-lock.json`; use `uv sync --frozen` and `npm ci`. | Updating a manifest without its lock or using an unlocked install. |
| Environment variable | A value supplied to a process changes its configuration. Shell values precede `.env.native` in native mode. | `scripts/dev.py`, `scripts/init_env.py`; set a port with `--frontend-port 5174`. | Posting secrets or assuming root Compose `.env` reaches native Python. |
| Configuration profile | A safe default group for a use case. Native uses SQLite/demo; full uses Compose services/demo. | `.env.native.example`, `.env.example`, `docs/deployment/CONFIGURATION_PROFILES.md`; run the doctor for the chosen mode. | Treating demo embeddings or external credentials as automatic. |
| Process management | The launcher owns specific child PIDs and controls only them. | `scripts/dev.py`, `scripts/stop.ps1`; start then use `python scripts/dev.py --action status`. | Killing every Python/Node process to free a port. |
| Migration | A versioned schema change preserves a database's evolution. Alembic owns DevCollab schema. | `backend/migrations`, `scripts/dev.py`; native startup compares revision and backs up before pending upgrade. | Creating all tables or stamping head after a failure. |
| Health check | An HTTP or worker probe reports a particular condition. | `backend/app/main.py`, `compose.yaml`; request `/health/live` and `/health/ready`. | Calling liveness proof of database readiness. |
| Liveness | A process responds; it may still be unable to serve real work. | `backend/app/main.py`; a live API can return ready 503 during migration. | Restarting healthy process loops instead of fixing its dependency. |
| Readiness | Required dependencies and schema are usable. The launcher waits for it before opening Vite. | `backend/app/main.py`, `scripts/dev.py`; check `/health/ready`. | Routing users to an API before its migration finishes. |
| Docker image | A built filesystem and program template. Compose builds backend/frontend images. | `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile`; `docker compose build`. | Confusing an image rebuild with deleting stored data. |
| Container | A running instance of an image. The stack has distinct API, worker and scheduler containers. | `compose.yaml`; `docker compose ps` shows health and status. | Assuming a healthy API proves a worker can process jobs. |
| Docker volume | Persistent container data outside an image. PostgreSQL data lives in a named volume. | `compose.yaml`; `docker compose stop` preserves it. | Using `down -v` as routine troubleshooting. |
| Docker Compose | A declaration of connected services and startup rules. | `compose.yaml`; `python scripts/dev.py --mode docker`. | Checking for old `docker-compose` and missing working `docker compose`. |
| Background worker | A separate process executes queued jobs. Full mode uses Celery; native mode uses bounded local work. | `backend/app/intel.py`, `compose.yaml`; launcher pings the full-mode worker. | Reporting a queued job as completed or expecting native crash durability. |
| Logging | Bounded event records help diagnose startup without dumping private requests. | `scripts/dev.py`, `.devcollab/logs/`; inspect failure category after a start. | Sharing raw logs or logging tokens and private prompts. |
| Port binding | A process reserves an address and number. API, Vite and Docker web ports must be free. | `scripts/doctor.py`, `scripts/dev.py`; use `--backend-port 8001 --frontend-port 5174`. | Killing unrelated listeners instead of choosing a free port. |
| Reverse proxy | A web server forwards frontend API paths to the backend. Full mode uses Nginx. | `infrastructure/nginx/default.conf`, `compose.yaml`; web port 8080 proxies `/api/v1/`. | Blaming frontend assets for an upstream API readiness failure. |
| Startup orchestration | Ordered checks, migration, process launch and health verification. | `scripts/dev.py`, thin `start.sh`/`start.ps1`; run `--mode native --install` once. | Launching Vite while install or migration failed. |
| Graceful shutdown | Stop owned work and allow processes to exit cleanly. | `scripts/dev.py`, `scripts/stop.ps1`; use `--action stop`. | Deleting state or killing other applications to clear a stale PID. |
| CI smoke test | A small hosted run checks whether a supported workflow actually starts. | `.github/workflows/checks.yml`; Windows job checks migration, API, Vite, status and stop. | Claiming a physical laptop or real provider passed because CI passed. |
| Cross-platform compatibility | Share core logic and use small OS wrappers for command syntax. | `scripts/dev.py`, `start.ps1`, `start.sh`; pass the same mode and ports. | Assuming Linux shell syntax works directly in Windows PowerShell. |

## Interview questions and answers

1. **Why use a virtual environment?** It keeps this checkout's Python dependency versions separate from other projects and the system interpreter.
2. **What does `uv sync --frozen` protect?** It refuses to resolve a new lock, so the checked-in dependency graph remains the install source.
3. **Why does `npm ci` remove an old package tree?** It installs the exact lockfile tree from a clean state, revealing stale or incomplete installs.
4. **Where do native settings come from?** The launcher reads `.env.native`; explicit shell variables take precedence, then application defaults apply.
5. **Why keep `.env.native` out of Git?** It can contain private signing keys and provider credentials specific to a developer's machine.
6. **What makes a startup script safe to repeat?** It preserves existing private files/data, detects an owned running instance, and checks readiness before success.
7. **How is an owned process different from an arbitrary PID?** The launcher records identity and uses a private loopback control token before stopping its children.
8. **What if a process record is stale?** Verify identity and health, clear only the obsolete launcher state, and never signal an unrelated reused PID.
9. **Why migrate before API readiness?** Code expecting new columns cannot reliably serve requests against an older schema.
10. **Why back up SQLite with its online backup API?** It captures a consistent view including committed WAL changes while the database is live.
11. **What should follow a failed migration?** Stop normal startup, preserve original and backup, inspect revision/error category, then plan a reviewed recovery.
12. **Can a live API be unready?** Yes. `/health/live` checks the process; `/health/ready` also checks database/schema requirements.
13. **What does a frontend 200 prove?** It proves the page is reachable, not that API, worker or external providers all work.
14. **How do you diagnose a port conflict?** Use the doctor/status and OS listener inspection; stop an owned instance or choose another port.
15. **What is a Docker image?** A built application filesystem and start definition; runtime data belongs in volumes or external services.
16. **Why preserve a Compose volume?** It can contain PostgreSQL data that survives image/container replacement.
17. **What does Compose `depends_on: service_healthy` provide?** It delays dependent startup until the declared dependency's probe passes; it does not guarantee future availability.
18. **Why ping Celery after Compose starts?** A running container may still have no worker answering through the configured broker.
19. **What is the native-mode worker limitation?** Bounded in-process jobs use shared business logic but cannot promise worker crash recovery.
20. **Why distinguish demo embeddings from semantic embeddings?** Deterministic test vectors verify plumbing; they do not show real semantic retrieval quality.
21. **Why rotate launcher logs?** A long-running local project otherwise consumes unbounded disk space.
22. **What goes into a shareable diagnostic report?** Tool, version, status and correction categories; no raw secret values, full URLs or private content.
23. **Why use a reverse proxy?** It serves the built app and routes API paths under one web origin in full mode.
24. **Why run a Windows smoke job if Linux tests pass?** PowerShell, paths, executable shims and process behavior differ across operating systems.
25. **What can a hosted Windows pass establish?** Its runner's defined install/start/stop path works; it cannot certify an owner's laptop or policy restrictions.
26. **Why test a path containing spaces?** Quoting bugs often appear only when a checkout or SQLite file has spaces.
27. **How do you update safely?** Save local work, fetch, fast-forward the intended branch, back up data, then run locked installs and migrations.
28. **Why avoid `docker compose down -v` in troubleshooting?** It deletes named volumes, including the application database.
29. **How is a frontend build different from browser acceptance?** Build checks types/bundling; browser tests exercise real routes and interactions.
30. **What should an error message reveal?** An actionable failure category and retry guidance, without connection strings, tokens or stack traces.
