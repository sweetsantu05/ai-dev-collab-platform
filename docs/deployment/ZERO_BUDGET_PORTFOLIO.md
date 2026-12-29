# Zero-budget public portfolio candidate

**Status: prepared locally, not deployed.** No Cloudflare, Render or Neon account is connected to this work, no public URL has been tested, and no paid or card-backed resource is authorized. Stop at any signup screen requiring a card, billing activation, trial conversion, auto-upgrade, or pay-as-you-go setting. Do not substitute a temporary database for persistent demo data.

## Verified terms and decision boundary

On 2026-12-29, the [Cloudflare Pages limits source](https://github.com/cloudflare/cloudflare-docs/blob/e2d5f6ce237f3e89c06d3bf93b4a8620d82577f0/src/content/docs/pages/platform/limits.mdx) listed 500 Free builds/month, one concurrent build, 20,000 files/site and 25 MiB/file. Pages Functions count against the [Workers Free limit](https://github.com/cloudflare/cloudflare-docs/blob/e2d5f6ce237f3e89c06d3bf93b4a8620d82577f0/src/content/docs/workers/platform/limits.mdx) of 100,000 requests/day; excess requests receive Error 1027. The [Pages routing guide](https://github.com/cloudflare/cloudflare-docs/blob/e2d5f6ce237f3e89c06d3bf93b4a8620d82577f0/src/content/docs/pages/configuration/serving-pages.mdx) confirms `index.html` fallback when there is no root `404.html`. These are published limits, not an account signup check.

The [Neon plan source](https://github.com/neondatabase/website/blob/0c1b974d34eac44fafe8217821ae3531370da18a/content/docs/introduction/plans.md) listed Free at $0/month with 100 CU-hours/project/month, 1 GB storage/project, 5 GB public transfer/project/month, 5-minute compute scale-to-zero, a six-hour instant restore window and one manual snapshot. The [Neon pgvector guide](https://github.com/neondatabase/website/blob/0c1b974d34eac44fafe8217821ae3531370da18a/content/docs/extensions/pgvector.md) says the extension is available on every plan without an add-on. Neon AI Gateway credits require a payment card; **do not enable it**.

The Cloud environment returned HTTP 403 while fetching [Render's Free documentation](https://render.com/docs/free). Render Free's current web-service limits, signup/card requirement, filesystem policy and service availability are therefore **unverified** here. Its free web service is a conditional candidate only. Before creating any service, inspect Render's official Free page and its actual signup/instance selector. If it requests a payment method or billing activation, stop. Repeat the account check for Cloudflare and Neon. No provider account was created in this checkpoint.

## Compatibility matrix

| Requirement | Cloudflare Pages Free | Render Free candidate | Neon Free | Portfolio decision |
|---|---|---|---|---|
| React/Vite, HTTPS, SPA routes | Static assets and Pages Function REST proxy; platform `pages.dev` HTTPS | — | — | Build `frontend/dist`, keep the API same-origin at `/api/v1`; no custom domain. |
| FastAPI HTTP/health | — | One Python web process, **subject to Free verification** | — | `backend/start_portfolio.py` binds `0.0.0.0:$PORT`; `/health/live` and `/health/ready` remain. |
| PostgreSQL, pgvector, persistent data | — | No local disk dependency | Free Postgres with `vector` extension, within quotas | Neon direct connection with TLS and a two-connection application pool. Migrate once before service startup. |
| Redis | — | Free reliability not established | — | Optional dashboard cache stays off; SQL remains the source of truth. |
| RabbitMQ and dedicated Celery worker/beat | — | No verified ₹0 durable worker/broker combination | — | Not hosted. Preserve full Docker mode locally. Do not route public requests to an in-memory job queue. |
| Background AI/repository jobs | — | API-local mode only for the private owner; restart can interrupt work | SQL job rows persist | Public guest cannot create jobs. API-local execution is an explicitly limited demo path, not durable worker acceptance. |
| WebSockets | Static Pages Function is REST-only here | Direct `wss://` to FastAPI, conditional on Free support | — | First-frame bearer and SQL revocation checks remain; reconnect/polling handles interruptions. Test on the actual public URL. |
| Authentication and public access | Same-origin REST proxy preserves Secure, HttpOnly, Strict refresh cookie | JWT/session checks and read-only guest guard | Durable sessions and rate buckets | One synthetic verified viewer is seeded locally. `/auth/portfolio-demo` issues a one-hour guest session; no public registration, password login or writes. |
| Files/uploads | Serves bundled static files | No application upload endpoint or persistent file requirement | — | No real personal data or file uploads. Screenshots and fixture repo are bundled/seeded. |
| AI, GitHub, SMTP | — | No paid provider or mail worker | — | Deterministic demo AI, fixture repository and disabled SMTP/identity email. Live integrations remain in local/full source, not this public mode. |

This is a **browseable live application over synthetic data**, seeded by a private local owner account before the public profile starts. The public viewer can inspect Overview, project issues, sprints, analytics, knowledge, fixture repository and discussion. Public write flows, password login, live email, external GitHub/AI, durable background processing and worker recovery are unavailable on this topology. The [full Docker configuration](../../compose.yaml) retains those features for local use.

## Repository configuration

Cloudflare Pages project: Git repository `sweetsantu05/ai-dev-collab-platform`, branch `feature/v1-release-readiness`, root directory `frontend`, build `npm ci && npm run build`, output `dist`. Set these **non-secret** Pages environment variables for both build and production:

| Name | Value |
|---|---|
| `VITE_PORTFOLIO_DEMO` | `true` |
| `VITE_WS_ORIGIN` | `https://<your-Render-service>.onrender.com` |
| `API_ORIGIN` | `https://<your-Render-service>.onrender.com` |

`frontend/functions/api/[[path]].js` proxies only `/api/v1/*` REST requests to the fixed HTTPS `API_ORIGIN` and sets `Cache-Control: no-store`. A failed upstream fetch returns a generic 503 with a 20-second retry hint for cold starts; it never switches to another host. The browser calls the Pages origin, so refresh cookies remain first-party. WebSockets use `VITE_WS_ORIGIN` directly with a bearer token in the first frame. No database, JWT or provider secret belongs in a `VITE_` variable or Pages source. `_redirects` and the Pages default SPA fallback serve client routes; Functions take precedence for `/api/*`. `_headers` adds browser security headers to static responses; check the CSP against the actual Pages/Render origins in the public browser acceptance.

Render candidate: create **only a Free web service if the current selector explicitly says ₹0/$0 and requires no card**. Use root directory `backend`, Python 3.12, build command `python -m pip install uv==0.13.9 && uv sync --frozen --no-dev --no-install-project`, and start command `.venv/bin/python start_portfolio.py`. Configure health path `/health/ready`. Do not add a disk, worker, Redis, database, cron, paid instance, auto-upgrade or card-backed trial. The entry point checks `PORT`, binds one Uvicorn worker to `0.0.0.0`, disables access logs and rejects external/paid provider settings. It never migrates the database automatically.

| Render environment variable | Exact value or source |
|---|---|
| `APP_ENV` | `portfolio` |
| `DATABASE_URL` | Neon direct URL with scheme `postgresql+psycopg://` and `?sslmode=require` (or `verify-full`); secret |
| `JWT_SECRET` | Stable, private random string of at least 32 characters; never rotate while sessions are active without a plan |
| `FRONTEND_ORIGIN` | Exact `https://<chosen-Pages-project>.pages.dev`, with no trailing path |
| `PORTFOLIO_GUEST_EMAIL` | `demo-portfolio-guest@example.org` if using the default seed namespace |
| `AI_PROVIDER` | `demo` |
| `EMBEDDING_PROVIDER` | `disabled` |
| `INTEL_JOB_MODE` | `local` (private owner only; public guest writes are rejected) |
| `PORT` | **Do not set**; Render supplies it dynamically |

Leave `MAIL_CAPTURE_DIR`, all `SMTP_*`, `REDIS_URL`, `CELERY_BROKER_URL`, `GITHUB_*`, `OPENAI_API_KEY` and `EMBEDDING_API_KEY` unset. The portfolio validator requires HTTPS, PostgreSQL, TLS mode and a canonical synthetic guest address, and rejects mail capture/SMTP. The launch script rejects optional external infrastructure and paid AI keys. Public password login is disabled; private owner maintenance requires a local loopback API with private configuration. The two-connection pool and pre-ping bound Neon usage and reconnect after scale-to-zero, but do not prove a production capacity target.

## Deployment order after the no-card checks

1. Create Cloudflare, Neon and Render accounts **only on explicitly free, non-billing paths**. Check the three current signup screens and Render Free terms before provisioning. Keep all services on Free and disable any automatic upgrade. If any provider insists on a card, stop and leave this branch unhosted.
2. Pick an available Pages project name and write down its expected `https://<name>.pages.dev` origin. Create one Neon **Free** project and copy its direct connection string into a private local shell. Replace only the URL scheme with `postgresql+psycopg://` for SQLAlchemy and retain `sslmode=require`; use the same URL later as Render `DATABASE_URL`. Never commit or paste it into a build log.
3. From a local checkout, with the Neon `DATABASE_URL` and a private stable `JWT_SECRET` in the process environment, run `cd backend && uv sync --frozen && uv run alembic upgrade head`. Revision 070 creates `vector`; in the Neon SQL Editor verify `SELECT extname, extversion FROM pg_extension WHERE extname='vector';` and `SELECT version_num FROM alembic_version;`. `uv run python -m alembic current` must match the source head. Do not use Neon's expiring or trial database offerings.
4. **Seed only synthetic data before enabling portfolio mode.** Temporarily run a local API against that same Neon database with `APP_ENV=development`, `AI_PROVIDER=demo`, `EMBEDDING_PROVIDER=disabled`, `INTEL_JOB_MODE=local`, `FRONTEND_ORIGIN=http://127.0.0.1:5173`, the same `JWT_SECRET`, and a private local `MAIL_CAPTURE_DIR`. Start `uv run uvicorn app.main:app --host 127.0.0.1 --port 18091 --no-access-log` from `backend`. In a second terminal set `APP_ENV=development`, `AI_PROVIDER=demo`, `MAIL_CAPTURE_DIR` and a **private** `DEVCOLLAB_DEMO_PASSWORD` (12+ characters), then run `python scripts/seed_demo.py --portfolio-guest --api-url http://127.0.0.1:18091/api/v1` from the repository root. This helper refuses non-loopback API URLs and non-demo mode. Stop the local API; delete the private local mail capture after verifying the guest membership. Never make the temporary development API public.
5. Create the conditional Render Free web service using the settings above. Wait for `/health/live` then `/health/ready` to return 200. If readiness is 503, inspect Neon reachability and migration head; do not reset the database. Confirm `POST /api/v1/auth/portfolio-demo` returns a synthetic verified viewer and that guest write attempts return 403. Do not publish the private owner password.
6. Create the Cloudflare Pages Free project from the same feature branch and configure the three Pages variables. Build and deploy. If the chosen Pages name differs, update `FRONTEND_ORIGIN` on Render to the actual origin before testing auth. Open the exact `pages.dev` URL in a fresh browser, use **Explore read-only demo**, inspect synthetic workspace data, refresh, navigate directly to `/overview`, wait through a Render cold start, and test `/api/v1/health/ready` through Pages. Check `wss://` reconnect and sign-out. A public URL is accepted only after this browser journey succeeds.
7. Keep a private backup plan. Before future migrations, use `pg_dump --format=custom --dbname="$NEON_DIRECT_URL" --file=devcollab-demo.dump` from a private shell (the libpq URL uses `postgresql://`, unlike SQLAlchemy's `postgresql+psycopg://`). Encrypt and store the dump privately, inspect it with `pg_restore --list`, and rehearse restore into a separate Free branch/database within quota. Do not publish dumps or rely only on the six-hour restore window. Monitor Neon storage/compute/transfer and Cloudflare Function requests; stop traffic or disable the demo at Free limits instead of upgrading.

## Local checks and operational limits

From the checkout: `cd backend && uv sync --frozen && uv run pytest -q && uv run ruff check app tests migrations start_portfolio.py && uv run mypy app --ignore-missing-imports`; `cd frontend && npm ci && npm test && VITE_PORTFOLIO_DEMO=true VITE_WS_ORIGIN=https://example.onrender.com npm run build`. A disposable migrated SQLite fixture can exercise `seed_demo.py --portfolio-guest`; it does **not** certify Neon connectivity. The existing Compose integration suite exercises PostgreSQL/pgvector and the complete local worker topology.

Render sleep/cold starts, its exact limits, Pages Function availability on the account, direct WSS support, browser behavior with the proxy, Neon quotas and public traffic must be verified on the actual free accounts. The public guest uses a one-hour session; no public mutations are allowed. Auth rate buckets use the Render-visible source address, so multiple visitors routed through one Pages egress may share a limit and receive 429. Private-owner jobs run only during a manually operated local session and can be interrupted without Celery reconciliation. No scheduler means expired guest sessions and other retention rows need a reviewed manual cleanup procedure. Registration, password login, verification, recovery and invitations are disabled publicly because no SMTP worker exists. Local Docker remains the way to demonstrate the complete write and durable worker flows. This topology is not a production release.
