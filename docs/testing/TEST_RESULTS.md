# Recorded test results

Results are scoped observations, not a claim that all SPEC acceptance criteria pass. The chronological source is [DEVELOPMENT_PROGRESS.md](../DEVELOPMENT_PROGRESS.md).

At the security checkpoint, the backend suite passed 58 cases with 85% statement coverage, Ruff passed and mypy checked 20 app modules with missing third-party stubs ignored. Later provider response bounds added targeted negative tests; consult the next progress entry for the final count.

Frontend unit regression passed five tests and the TypeScript/Vite production build passed. Native Chromium regression passed seven workflows with the PostgreSQL-only vector workflow explicitly skipped; actual PostgreSQL vector and planning browser checks passed separately. Docker's combined rerun initially exposed a stale Nginx backend address and stale frontend image; these are defects to fix and rerun, not successful acceptance evidence.

Executed service checks include PostgreSQL issue allocation/CAS/rollback/tenant isolation, real RabbitMQ/Celery review delivery, scheduled abandoned-record recovery, Redis cache TTL/invalidation and real service outage fallback, actual pgvector model/tenant isolation and concurrent atomic tool confirmations. None of these imply a paid provider was called. No paid AI calls were made.

Prometheus authenticated scrape/config/alerts and Grafana provisioning passed. Grafana datasource upstream 403 remains an environment-specific blocker. Dependency and secret scan scope is in SECURITY_REVIEW.md. Remote Actions before the security expansion passed through commit 33ea806; the expanded integration workflow needs its own observed remote result.
