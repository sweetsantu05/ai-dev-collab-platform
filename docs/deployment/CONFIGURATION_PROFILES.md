# Local configuration profiles

The application uses environment variables. The backend reads its **process environment** through `backend/app/db.py` and other feature modules. It does not automatically read any `.env` file. Keep private files out of Git; `.env` and `.env.*` are ignored, while the two example files are tracked.

## Native development

Run `python scripts/init_env.py --mode native` from the checkout root. It creates `.env.native` once with a random signing key and preserves any existing file. `python scripts/dev.py --mode native` creates it if missing and loads it into its child processes. For manual Alembic and Uvicorn commands, set the variables in the same terminal; the backend does not load this file itself. Shell variables take precedence over file values in the launcher. The backend's defaults apply to variables absent from both.

The native example sets SQLite, a local frontend origin, deterministic demo AI, disabled embeddings, local background execution and no Redis or GitHub integration. `DATABASE_URL=sqlite:///./devcollab.db` resolves relative to the backend working directory. The SQLite database is never reset by the initializer. Local background tasks run in the API process and are not a durable substitute for the Celery worker. Keyword retrieval is available; pgvector semantic retrieval requires PostgreSQL and a configured embedding provider. A blank GitHub token disables server-managed GitHub reads.

Use a persistent private `JWT_SECRET` of at least 32 characters. If you select `AI_PROVIDER=openai`, configure its key and cost controls explicitly. Do not put real provider credentials in the example file.

## Full infrastructure

Run `python scripts/init_env.py` (equivalent to `--mode docker`). It creates `.env` once with random local PostgreSQL, RabbitMQ, JWT, metrics and Grafana values. Compose reads this file for `${...}` substitution, and `compose.yaml` explicitly passes service settings. `APP_ENV=development`, demo AI and disabled embeddings remain the defaults. `docker compose --profile monitoring up` opts into monitoring; ordinary `docker compose up` leaves it off. PostgreSQL, Redis, RabbitMQ, migrations, API, Celery worker and scheduler are part of the full stack. Compose named database and broker volumes persist across ordinary stops.

Compose gives the calling shell priority over `.env` for interpolation. `compose.yaml` then sets the container environment; a container does not read the host file directly. Check `docker compose config --quiet` without printing expanded secrets. Keep `.env` out of issue reports and commit diffs.

Neither initializer overwrites a private file. Neither installs dependencies, migrates a database or starts services. Production configuration is separate: `APP_ENV=production` requires PostgreSQL, an HTTPS frontend origin and a stable private JWT key, as enforced by `backend/app/db.py`.
