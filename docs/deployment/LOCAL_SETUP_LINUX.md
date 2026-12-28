# Linux and macOS local setup

Install Git, Python 3.12–3.14, uv, Node.js 24 and npm. Docker Engine/Desktop with Compose v2 is optional for native work. The checked-in uv and npm locks determine project dependencies.

```sh
git clone https://github.com/sweetsantu05/ai-dev-collab-platform.git
cd ai-dev-collab-platform
python3 scripts/doctor.py --mode native
sh scripts/start.sh --mode native --install
```

Open `http://127.0.0.1:5173/`. Later starts omit `--install`. Pass `--backend-port 8001 --frontend-port 5174` for conflicts. Ctrl+C stops the foreground launcher; `python3 scripts/dev.py --action status|stop|restart` manages an owned instance from another terminal. Add `--seed-demo` only when synthetic fixtures are wanted.

For full infrastructure, run `python3 scripts/doctor.py --mode docker`, then `sh scripts/start.sh --mode docker`. Compose runs PostgreSQL/pgvector, Redis, RabbitMQ, migration, API, worker, scheduler and frontend. Open `http://127.0.0.1:8080/`; use `--frontend-port 8081` when needed. `python3 scripts/dev.py --mode docker --action stop` preserves volumes. Monitoring is optional. Default AI is deterministic demo and embeddings are disabled. Isolated browser acceptance uses explicit `infrastructure/embedding-test.yaml` and `infrastructure/test-mail.yaml` overlays, not real providers.

In managed Cloud, reserved ports or an approved build CA may require custom ports and a local Compose override; keep TLS verification enabled. The full Cloud smoke and limits are recorded in [full infrastructure mode](FULL_INFRASTRUCTURE_MODE.md). See the [quick start](QUICK_START.md) for updating, [database recovery](DATABASE_RECOVERY.md) for migration/backup, and [troubleshooting](TROUBLESHOOTING.md) for failures. Never delete database volumes as a routine fix.
