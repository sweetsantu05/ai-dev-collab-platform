# Linux local setup

Prerequisites: Git, Docker Engine with Compose v2, Python 3.12+, uv, Node.js 24 and npm. Use the checked-in lockfiles. No paid AI service is needed.

```sh
git clone https://github.com/sweetsantu05/ai-dev-collab-platform.git
cd ai-dev-collab-platform
git switch feature/devcollab-initial-platform
python3 scripts/init_env.py
docker compose up -d --build --wait
```

Open localhost:8080 yourself after startup. `.env` is generated privately and preserved on repeat runs; never commit it. Compose runs migrations before API/worker startup. PostgreSQL/Redis/RabbitMQ have internal-only ports; the web listener binds loopback. To select another port, set `WEB_PORT` for every Compose invocation. Default review is deterministic demo; embeddings are disabled. A fixture repository is explicitly synthetic.

For isolated browser acceptance, add `-f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml` to Compose startup. These enable deterministic test vectors and private capture of synthetic verification/reset mail. They are not production email delivery. `TEST_MAIL_CAPTURE_DOCKER=1 TEST_VECTORS=1` enables the corresponding browser cases. Keep an isolated project name and use `TEST_COMPOSE_PROJECT` to match it.

For source development, run `uv sync --frozen`, `uv run alembic upgrade head`, and `uv run uvicorn app.main:app --port 8000` in backend; then `npm ci` and `npm run dev` in frontend. Default SQLite is useful for basic API development but cannot verify PostgreSQL row locks or vector operations. Use one persistent private JWT_SECRET across API processes if you configure multiple workers. The root `.env` is consumed by Compose; do not assume native backend settings automatically load it.

In managed Cloud, host 8000–8002/8080 may be reserved: use API8010/Vite5174 with `API_PROXY_TARGET=http://127.0.0.1:8010` and `FRONTEND_ORIGIN=http://localhost:5174`. Build through `infrastructure/cloud-build.yaml` when platform CA trust is required; preserve provided proxy/trust variables. Offer a preview only after a successful build and use the platform-supported preview mechanism.

Stop with `docker compose down`. Do not add `-v` unless intentionally deleting your own disposable data. See TROUBLESHOOTING.md before recreating anything.
