# Test strategy

Use isolated synthetic data and deterministic providers by default. Layer evidence rather than treating any one suite as proof of the whole system.

- Backend pytest uses a fresh SQLite database per test through dependency overrides. Test behavior, authorization, rollback, stale versions, rate limits, malformed output and absent dependencies. SQLite does not prove PostgreSQL locking/vector behavior.
- PostgreSQL/Redis/RabbitMQ/Celery scripts exercise real services: transactions, worker dispatch, cache TTL/outage, vectors, concurrent tools and scheduled recovery. They create synthetic fixtures, and failure must not be translated into a success status.
- Frontend Vitest tests forms, safe Markdown and review interactions with mocked HTTP. TypeScript/Vite builds check compilation/bundling. Mocks cannot establish server permission enforcement.
- Playwright runs against an actual application. Account, planning/rollback/order, pagination, messaging, knowledge, repository, vector, tools and navigation workflows assert persisted postconditions. Vector and mail-dependent cases explicitly skip unless the isolated fixtures are configured.
- Axe checks currently cover overview/dialog; viewport checks cover six widths. These are useful scoped checks, not complete WCAG acceptance. Full screen-reader, contrast, motion and all-page audit remains work.
- CI starts a fresh Compose project, runs native checks/audits and service/browser checks, preserves failure evidence, then stops containers. Remote status must be observed; actionlint validates workflow syntax, not successful execution.

Run targeted tests while changing a feature, then a full regression at meaningful checkpoints. A meaningful concurrency test races independent requests against PostgreSQL and checks both statuses and committed effects/audit. A meaningful negative test uses a valid identity with an unauthorized nested resource, not only a missing token. Test external API failure/size/schema using mocks, without paid calls.

Never weaken throttles for a convenient test pass. Repeated suites against a preserved test database can correctly hit IP buckets. Use fresh isolated data or wait for expiry. Keep private mail and tokens out of artifacts/logs. Browser traces may contain synthetic session state; retain only restricted, short-lived diagnostic artifacts.
