# DevCollab AI

Build together. Ship smarter.

DevCollab is a developer collaboration application with project/issue/sprint planning, persistent team discussion, notifications, repository search, AI review and a source-cited assistant. It is under active development with AI assistance. [SPEC.md](SPEC.md) defines the product; the [feature matrix](docs/FEATURE_MATRIX.md) distinguishes implementation, executed evidence and remaining acceptance.

## DevCollab Liquid

The interface uses floating navigation, solid reading surfaces, responsive controls, and reduced transparency and motion preferences. Guided onboarding leads into the workspace dashboard, with dedicated views for assigned work, project planning, AI review, repository intelligence, knowledge and collaboration. The current [Aurora design brief](docs/AURORA_DESIGN_BRIEF.md), [UI progress](docs/UI_UX_PROGRESS.md), [design system](docs/DESIGN_SYSTEM.md), and [frontend performance note](docs/FRONTEND_PERFORMANCE.md) document the latest shell refinement and its acceptance limits.

![Actual DevCollab Liquid workspace with synthetic audit data](docs/assets/liquid/after/overview-light-1440.jpg)

[Dark workspace](docs/assets/liquid/after/overview-dark-1440.jpg) · [Mobile](docs/assets/liquid/after/responsive-overview-dark-390.jpg) · [Before audit](docs/UI_UX_AUDIT.md)

## Working features

- Accounts, Argon2 passwords, rotating refresh cookies, revocable sessions, profile/password controls and development recovery capture.
- Tenant-scoped workspaces, roles, invitations and ownership. Projects include versioned issues, comments, dependencies, sprints, filtered pagination and persistent board ordering with optimistic rollback. My Work lists the current user's assignments across projects in the active workspace.
- Authorized WebSockets, persisted messages, presence, unread state and notifications. The workspace notice socket refreshes the bell on new/read events; REST polling covers disconnects. Explicit grants protect private channels. Existing grantees can transfer or recover channel management when eligible.
- Durable streaming assistant requests with idempotent keys, cancellation/recovery, explicit request-data cleanup and source references.
- Durable demo AI review with findings, cancellation/retry and bounded Celery reconciliation; knowledge CRUD/project links/revision history and private conversations with source citations.
- Synthetic and approved GitHub snapshots, project repository associations, issue references to commits and pull requests, keyword search, configurable pgvector retrieval, and configured-token/webhook integration.
- Expiring private tool previews with explicit atomic issue confirmation; grouped command palette, theme and responsive navigation.

FastAPI/Python 3.12, SQLAlchemy/Alembic, PostgreSQL/pgvector, Redis, RabbitMQ/Celery, React/TypeScript, TanStack Query, Vite, Nginx, pytest/Vitest/Playwright and Prometheus/Grafana form the stack. A modular monolith owns business transactions; API, worker and scheduler run as separate processes. See the [architecture diagram](docs/architecture/SYSTEM_ARCHITECTURE.md).

## Quick start

For native development install Git, Python 3.12–3.14, uv, Node.js 24 and npm. Docker is optional. The [quick start](docs/deployment/QUICK_START.md) covers both modes and updates.

```sh
git clone https://github.com/sweetsantu05/ai-dev-collab-platform.git
cd ai-dev-collab-platform
python3 scripts/doctor.py --mode native
sh scripts/start.sh --mode native --install
```

Open http://127.0.0.1:5173, register an account and create a workspace. Windows: `.\scripts\start.ps1 -Install` in PowerShell. For the full stack run `sh scripts/start.sh --mode docker` or `.\scripts\start.ps1 -Mode Docker`. The launcher preserves existing private configuration and data. [Linux](docs/deployment/LOCAL_SETUP_LINUX.md), [Windows](docs/deployment/LOCAL_SETUP_WINDOWS.md) and [troubleshooting](docs/deployment/TROUBLESHOOTING.md) cover the details. Cloud may reserve the default ports; pass explicit free ports.

## Configuration and demo mode

`scripts/init_env.py` generates POSTGRES_PASSWORD, BROKER_PASSWORD, JWT_SECRET, METRICS_TOKEN and GRAFANA_PASSWORD; preserves existing settings; and creates a private file. WEB_PORT controls local frontend binding. Native API additionally uses DATABASE_URL, FRONTEND_ORIGIN and APP_ENV; the root Compose `.env` is not automatically loaded by native settings.

AI_PROVIDER defaults to `demo`: a deliberately narrow deterministic review rule and passage-quoting assistant, visibly labeled in the UI. EMBEDDING_PROVIDER defaults to `disabled`; the explicit embedding-test overlay supplies deterministic hash vectors for infrastructure tests, not semantic intelligence. No paid AI calls are needed or have been made for recorded acceptance. Real provider adapters require configured secrets and per-request consent; live quality remains unverified.

Optional repository variables are GITHUB_INTEGRATION_TOKEN, GITHUB_ALLOWED_REPOSITORIES and GITHUB_WEBHOOK_SECRET. This dedicated server credential is constrained to approved repositories. Optional GitHub identity linking separately uses GITHUB_OAUTH_CLIENT_ID, GITHUB_OAUTH_CLIENT_SECRET and GITHUB_OAUTH_REDIRECT_URI; it discards the exchanged token and does not grant repository access. Never reuse an unrelated credential. See [integration security](docs/security/GITHUB_INTEGRATION.md) and [identity authorization](docs/integrations/GITHUB_AUTHORIZATION.md). Transactional SMTP delivery now uses an encrypted durable outbox when explicitly configured; `infrastructure/test-mail.yaml` enables private synthetic capture in an isolated test stack. Live SMTP acceptance remains pending.

An optional manager-supplied, repository-specific read credential is encrypted with `GITHUB_CREDENTIAL_KEYS` and expires explicitly. See [credential setup and rotation](docs/integrations/GITHUB_CREDENTIALS.md). It is separate from the OAuth identity link and existing configured-token mode.

## Development and checks

Backend, from backend: `uv sync --frozen`, `uv run alembic upgrade head`, `uv run uvicorn app.main:app --port 8000`. Frontend, from frontend: `npm ci`, `npm run dev`. Native API docs are `/docs`; SQLite development cannot verify PostgreSQL locks/vectors.

Backend checks: `uv run pytest -q`, `uv run ruff check app tests migrations`, `uv run mypy app --ignore-missing-imports`. Frontend checks: `npm test`, `npm run build`. Install Chromium with `npx playwright install chromium`, then run browser tests against E2E_BASE_URL. Mail/vector cases require explicit fixtures; skipped tests are not passing acceptance evidence.

Real-service checks run inside the backend container, for example `docker compose exec -T backend python - < scripts/verify_transactions.py`. Worker/vector/tool/reconciliation scripts check separate contracts. The [test strategy](docs/testing/TEST_STRATEGY.md), [results](docs/testing/TEST_RESULTS.md) and [progress log](docs/DEVELOPMENT_PROGRESS.md) state actual outcomes. CI includes a clean Compose build, audits and service/browser checks; inspect the current run rather than assuming a valid YAML means success.

## Actual screenshots

Captured from the running application with synthetic data:

![My Work with synthetic assignments, dark theme at 320 pixels](docs/assets/liquid/my-work/dark-320.png)

[Project board](docs/assets/liquid/projects/kanban-dark-1440.png) · [Mobile project repository panel](docs/assets/liquid/projects/repository-association-light-390.png) · [AI review](docs/assets/liquid/reviews/review-workspace-light-1440.png) · [Mobile collaboration](docs/assets/liquid/collaboration/collaboration-dark-mobile-390.png) · [Engineering analytics](docs/assets/liquid/analytics/light-1440.png)

## Deployment, security and learning

The [engineering analytics guide](docs/ENGINEERING_ANALYTICS.md) explains the metrics, workspace scope, and report limits. The [synthetic demo](docs/DEMO_WALKTHROUGH.md) shows how to seed and present the working application. The [v1 release report](docs/release/V1_RELEASE_REPORT.md) and [release checklist](docs/RELEASE_CHECKLIST.md) separate verified work from remaining acceptance before any merge.

No production deployment is claimed. Read [production preparation](docs/deployment/PRODUCTION_DEPLOYMENT.md), [backup/recovery](docs/deployment/BACKUP_AND_RECOVERY.md), [threat model](docs/security/THREAT_MODEL.md), [permission matrix](docs/security/PERMISSION_MATRIX.md) and [security review](docs/security/SECURITY_REVIEW.md). Report vulnerabilities privately to the repository owner through GitHub private reporting if available; do not post credentials or exploit details publicly.

The [₹0 portfolio guide](docs/deployment/ZERO_BUDGET_PORTFOLIO.md) describes a conditional Cloudflare Pages, Render Free and Neon Free read-only synthetic demo. It is prepared locally and has no verified public URL; the full application remains available through the local workflows above.

Known gaps include live GitHub OAuth and private credential acceptance, authorized repository discovery, real mail, large incremental indexing, autonomous model tool selection, historical analytics and complete load/accessibility/security acceptance. Managed Cloud Grafana datasource queries currently receive upstream403; scrape/config/provisioning checks pass separately. A local logical backup restore rehearsal does not certify production off-host/PITR recovery.

Start the [learning handbook](docs/learning/00_START_HERE.md), [interview practice](docs/interview/00_PROJECT_PITCH.md) and [demo walkthrough](docs/DEMO_WALKTHROUGH.md). Contributions should use a development branch, preserve tenant checks/transaction boundaries, include behavioral negative tests, update the matrix/progress and use synthetic providers. Explain AI assistance honestly and never claim unverified production outcomes.
