# Development progress
Fetched the specification from main at 54523fe. Created feature/devcollab-initial-platform. No application existed at this commit. Backend, browser client and infrastructure acceptance gates are pending.

## Recovery checkpoint — 10 December 2026
Recovered uncommitted backend, UI and infrastructure work from the interrupted run. Repaired the missing intelligence migration, registered its router and supplied missing frontend modules/styles. Local SQLite migration upgrade, downgrade and re-upgrade pass. Backend suite passes 13 tests; Ruff passes. Production TypeScript/Vite build passes. Added a project/issue persistence regression covering stale writes and tenant isolation. Browser workflow remains under investigation after timeout; no browser acceptance claim. PostgreSQL, Redis, broker and worker integration are still unverified in this recovery run.

Browser and sprint checkpoint: Chromium E2E passed (1 test, 14.6s), including register, workspace/project creation, assignment, persistent board move and 390px viewport overflow check. Corrected the assignee selector and redirected server logs during diagnosis. Vitest form retry test passes (1). Added sprint completion regression proving incomplete issues return to backlog and repeated completion conflicts. Both work-domain tests pass.

AI lifecycle checkpoint: all 16 backend tests pass. Verified deterministic demo review completion through an isolated database session factory, duplicate submission idempotency, conflicting key rejection, finding resolution with version conflicts, tenant isolation and broker outage persistence. Broker failure remains visible as a durable failed job. Real Celery worker delivery and PostgreSQL concurrency still require verification. No paid calls executed.

Review UI checkpoint: replaced raw findings JSON with structured evidence, source lines, severity filtering and resolve/dismiss actions. Extended Chromium E2E to submit a demo review and resolve its finding. E2E passes (1 scenario, 6.7s), frontend unit test passes, TypeScript and production build pass. Starting real Compose dependency verification next.

Real service checkpoint: built devcollab-api:local with the cloud CA overlay while retaining certificate validation. Compose applied the complete migration chain to PostgreSQL and started healthy backend, Redis, RabbitMQ and Celery worker. scripts/verify_worker.py ran inside the backend container and passed registration, workspace persistence, queued demo review, RabbitMQ delivery, Celery execution and persisted finding at source line 3. Worker logs show received and succeeded. PostgreSQL concurrency/recovery guarantees and full production stack remain to be tested.

## Reconciliation and real-service acceptance
Reconciled all 25 milestone rows against source and recorded checks. PostgreSQL API race script passed 12 concurrent issue creates, stale-edit winner/loser, atomic activity, invalid-assignee rollback and outsider denial. New isolated Compose project devcollab-acceptance created fresh PostgreSQL/RabbitMQ volumes and started all six services plus migration. Frontend image built with trusted cloud CA overlay. Chromium scenario against port 18080 passed (9.2s), including real broker-backed review and resolution. Existing devcollab data was preserved.

Actionlint 1.7.7 validated workflow via stdin with exit 0. Added missing frontend unit-test CI step. No remote Actions success claim. Full backend suite now passes 20 tests; Ruff passes. Four WebSocket tests cover authenticated presence, durable message revision/reconnection and malformed tokens/frames. Fixed uncaught TypeError on non-object JSON frames; policy close now returns 1008. Real socket fan-out, revoked membership and frontend reconnect tests remain.

Account recovery checkpoint: added public password recovery, reset and email verification routes, with generic recovery confirmation and safe error states. Frontend tests cover generic success and expired-token preservation. Three frontend tests and production build pass. Added socket negative tests for nested workspace mismatch and revoked bearer sessions; five collaboration tests pass. Added implementation-specific learning notes about locks, version compare-and-swap and leased presence.

## Phase 1 account security and member controls
Added password-change form, current-login identification, session revocation UI and role/removal/ownership controls. Seven identity tests pass including all-login invalidation and cross-account revocation denial. Six role tests cover all five roles and owner transfer/protection. Ruff and frontend build pass. Browser account scenario exposed recovery form success state surviving navigation; recovery route now remounts when its path changes.

Account Chromium scenario passes (10.7s), including profile save, password change with redirect, login with replacement password, current-session revocation, generic recovery confirmation and invalid reset-token error. Browser success confirmed recovery remount correction. Real delivered reset-token success remains covered at API level only.

## Phase 1 planning workflows
Connected project editing/date validation/archive, issue archive, labels/estimates/due dates, type/assignee/label filters, and persistent keyboard column ordering. Archived project controls are disabled. Expanded backend planning regression passes; full backend suite passes 30 tests and Ruff. Updated Chromium scenario passes failure rollback plus persistent ordering (8.1s) alongside existing issue/AI flows. Production build passes. Ordering uses stored positions with stable ID tie breaks; stale edits still return 409.

## Review retry and attempt isolation
Added retry endpoint with version precondition and retained workspace/provider consent checks. Added retry/cancel UI. Worker completion now requires its claimed row version as well as running status, preventing stale cancelled attempts overwriting a newer running attempt. Targeted lifecycle tests cover this race. Full automatic crash reconciliation remains incomplete; stalled jobs expire and require explicit retry.

## Cache and collaboration acceptance
Added Redis dashboard cache-aside reads, tenant/user/filter keys, 60-second TTL and committed activity-generation invalidation. Cache corruption/outage returns to SQL; authentication and DB rate limits remain independent. Cache/work tests (5) pass. Real Redis container smoke passed miss/roundtrip/TTL/deletion. Rebuilt API/worker and reran real PostgreSQL/RabbitMQ/Celery review smoke successfully.

Seven collaboration tests now pass, including active membership revocation on heartbeat, notification preferences, recipient-only mark-read, duplicate-message prevention and activity consistency. Two authenticated Chromium contexts passed live exchange, presence, mention unread/read and reload resynchronization (11.8s). Browser fixture requires TEST_MAIL_CAPTURE_DIR for isolated development verification mail; otherwise it explicitly skips. Frontend tests 4 pass and production build passes.

## Bounded scheduled job recovery
Added migration 060_review_recovery and persisted recovery_count, Celery beat scheduler, stale queued/running redispatch and a three-recovery budget before explicit retry is required. Version fencing prevents old attempt results winning. Regression simulates SystemExit during a worker call and confirms subsequent recovery and exhaustion. Migration roundtrip passes. A real scheduler/broker/worker smoke seeded an abandoned synthetic PostgreSQL record and observed beat redispatch/completion without invoking reconciliation from the checker. This validates recovery from persisted abandoned state; an actual OS-killed production worker was not tested.

## Connected knowledge and assistant
Added knowledge document creation/edit/archive and Markdown preview; private conversation history, question submission, deletion and stored source excerpts. Existing APIs now have a connected UI. Added react-markdown/remark-gfm with locked versions, skipped raw HTML and blocked remote images; sanitizer regression passes. Keyword retrieval/demo answers are explicitly identified. Knowledge/thread API tests verify stale edits, sources, archive exclusion and same-workspace conversation privacy. Browser document-to-answer/history/delete flow passes (6.0s). Frontend suite passes 5 tests and production build passes. Lazy knowledge chunk is ~170 kB; primary bundle ~359 kB, without the previous >500 kB chunk warning.

Combined checkpoint regression: full backend suite 37 passed, Ruff passed; all 4 Chromium scenarios passed together (17.2s) on isolated native development services. Frontend 5 tests/build passed. No external paid calls.
