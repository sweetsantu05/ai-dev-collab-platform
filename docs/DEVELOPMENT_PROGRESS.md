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

## Connected repository snapshot indexing
Added fixture/public branch snapshot ingestion, commit pinning, shared path exclusions before downloads and storage, bounded blob decoding and atomic snapshot replacement. API tests cover fixture repeated indexing, failed-branch preservation, tenant retrieval and disconnect cleanup; mocked public test verifies only eligible paths are downloaded. Browser index/search/cited assistant/disconnect flow passes (6.0s). Public network ingestion uses at most 25 eligible UTF-8 files and a 30s budget plus a bounded in-flight request. Long-running asynchronous indexing, GitHub OAuth/private credential management and embeddings remain incomplete.

## Configurable embeddings and actual pgvector
Added fixed 64-dimension pgvector storage (migration 070), provider/model-scoped retrieval, disabled-by-default configuration, deterministic hash test embeddings and a consent-checked OpenAI embedding adapter. No paid calls executed. Test vectors are explicitly labeled and do not establish semantic quality. UI supports embedding generation and vector search; assistant supports explicit vector context with stored retrieval mode.

Full backend suite passes 42 tests and Ruff. Frontend suite passes 5 tests/build. Actual PostgreSQL smoke passes vector distance, model separation, tenant scope, cleanup and vector-grounded demo answer. Acceptance stack uses infrastructure/embedding-test.yaml; production/default embedding provider remains disabled. Chromium vector generation/search/grounded answer flow passes (3.9s). Corrected exact-label selector for the mode combobox. Remote GitHub Actions runs through 95ac224 report success; subsequent changes require their own CI run.

## Configured GitHub access and signed webhooks
Added admin-only configured connections using a dedicated app token and explicit repository allowlist; platform Git credentials are not reused. Added integration status and configured source selection. Migration 080 stores only delivery metadata/digest. Signed bounded webhook receiver verifies HMAC/repository scope, handles duplicate IDs/payloads and marks synchronization required. Blocking SQL work runs in a threadpool. Targeted integration tests (2), existing repository/migration tests (9), Ruff and frontend build pass. Live private access, OAuth flow and real GitHub delivery remain unverified; OAuth is explicitly unsupported.

## Controlled tool registry and confirmed writes
Added one-call allowlisted tool schemas for source search/project/issue lookup and issue drafts. Drafts are user/workspace bound, expire after ten minutes and require a separate confirmed request. Refactored issue persistence so the preview claim, domain write and audit commit atomically; PostgreSQL concurrent confirmation smoke returns one issue and one confirmation event. Unknown tools, expired previews, other-user previews, archived projects and removed membership are tested. Throttling bounds invocations; pending expired user previews are cleaned during subsequent use. UI hides drafting for read-only roles. No unrestricted shell/URL tool or autonomous recursion exists.

Chromium preview/no-write/confirm/navigation scenario passes (6.0s). Captured and inspected docs/screenshots/controlled-tool-preview.png from the running synthetic workflow. Frontend tests (5) and build pass. Targeted tool suite (3) and work/migration tests (4) pass. Registry use is a controlled application workflow; model-selected tool-call orchestration is not implemented.

## Command palette, global search and responsive audit
Added Ctrl/Cmd+K native modal palette with keyboard selection, focus restoration, debounce and fetch cancellation, navigation/theme/workspace commands and grouped authorized results. Global search now includes knowledge, repositories, reviews and user-private conversations, with actual deep-link targets. Added direct repository/document reads, selected review routing and channel/conversation query navigation. SQL search test verifies tenant isolation, private threads and escaped wildcard input.

Chromium palette/deep-link/theme/workspace scenario passes (11.8s), with zero axe violations on the tested overview and open dialog. Horizontal overflow checks pass at 360, 390, 768, 1024, 1440 and 1920 widths. Captured and inspected actual dark desktop and mobile dialog screenshots. This is a bounded accessibility check, not a full WCAG conformance claim. Form spacing, dark error contrast, heading order and Markdown tables were refined. Frontend tests/build pass.

Navigation regression correction: the combined native suite initially had 6 passes, 1 failure and 1 expected vector skip. The failure exposed stale tab query parameters after switching from knowledge to assistant. Tab/conversation navigation now updates route state; targeted knowledge/search rerun passes 2 scenarios (13.2s). Backend full suite at this point passes 48 tests/Ruff. Do not count the initial combined run as a full pass.


### Security and operational verification checkpoint (2026-12-10)
- Added native 2 MiB counted-body enforcement, credential-safe validation/database errors, no-store API responses, defensive headers and SQL parameter hiding. Removed raw API query logging; Nginx access records now omit query strings.
- Durable review status/recovery metrics are restricted by a constant-time bearer check. Dashboard provisioning includes job status. Redis outage smoke actually stopped/restored Redis and verified SQL fallback plus denied unauthenticated access.
- Full backend regression: 58 passed, 85% statement coverage (2314 statements; 340 missed). Ruff and mypy over 20 application modules pass; missing third-party stubs are ignored. External provider malformed-output tests use fixtures only.
- Python dependency audit: 67 distributions, no known vulnerabilities; npm production dependency audit: zero known vulnerabilities. Redacted Git history Gitleaks scan passed. Bandit retains one reviewed LOW B105 false positive for the OAuth token_type literal bearer; no high/medium findings. These scans do not certify vulnerability absence.
- Monitoring: actual Prometheus scrape up=1, config/alert validation and Grafana database/dashboard provisioning pass. Grafana datasource query is blocked here by upstream 403 through managed networking. Full monitoring acceptance is pending; proxy/trust policy was preserved.
- Expanded CI with pinned action revisions, dependency audits, full-history redacted secret scan, clean Compose, PostgreSQL/broker/vector/tool/reconciliation smoke checks and synthetic-mail/vector browser regression. Actionlint 1.7.7 passes. Remote result pending until pushed.
- Docker regression initially found Nginx stale backend DNS after recreation. Added Docker DNS refresh; Nginx configuration validates. Browser rerun in progress.

- Final security regression: 61 backend tests pass, 85% statement coverage (2322 statements, 341 missed). Provider streaming bounds reject oversized responses, booleans, missing vectors and nonfinite/dimension errors using mocks. All eight Docker Chromium workflows pass (28.6s) with current rebuilt images, PostgreSQL/demo-vector overlay and private synthetic mail. Earlier reruns hit the unchanged 15/5-minute registration limit; only isolated APP_ENV=test counters were cleared before the passing suite. Nginx dynamic Docker DNS fixed the stale-upstream defect. Remote basic Actions through 33ea806 are confirmed successful.


### P0 board completeness checkpoint (2026-12-10)
- Added POST issue /move with current project/role/version checks, relative before/after anchors, server-authoritative lane ordering and atomic float-precision rebalancing. Neighbor versions advance during rebalance; stale clients receive conflicts. Same-column pointer drops and keyboard controls use the same endpoint.
- Board/issues/backlog now use server-side filters before bounded pagination, 50 visible rows plus one lookahead, clear page-local counts and previous/next controls. Changing filters resets the effective page. Concurrent writes may shift offset boundaries; keyset pagination is future scaling work.
- Executed: 64 backend tests passed, Ruff and mypy passed; five frontend tests and production build passed. Browser planning/rollback/reorder scenario passed (11.2s), and a separate 54-real-issue pagination/filter scenario passed (3.7s). Actual PostgreSQL transaction smoke passed with two concurrent same-version moves yielding exactly one 200 and one 409.
- Expanded remote Actions 48522425399 passed backend/frontend and clean Compose/service-smoke stages but failed browser regression. Logs and artifact download were denied by managed network 403; exact browser defect not yet available. Added GitHub browser reporter for actionable check annotations on the next run; no success claim or weakened gate.


### Authentication boundary and recovery acceptance (2026-12-10)
- Added explicit rejection of foreign Origin on cookie refresh/logout, and required the configured Origin in production in addition to the custom header/CORS boundary. Eight identity tests passed, including wrong-origin/missing-production-origin cases.
- Shared private synthetic mail reader between browser tests. Account flow now verifies successful password reset, sign-in with the new password and single-use rejection, beyond its invalid-token scenario. Native account/collaboration browser checks passed (17s total). No mail tokens are logged.
- PostgreSQL backup rehearsal passed: 0600 private custom-format dump restored into a separate random database; selected counts, Alembic revision and pgvector extension matched. Only the rehearsal database/temp dump were removed; original volumes were preserved. This does not verify off-host/PITR production recovery. Added the same guarded APP_ENV=test rehearsal to CI.
- Remote Actions 48523829004: 8 browser workflows passed, account recovery failed waiting for success UI. The reporter exposed this through check annotations despite blocked log/artifact downloads. Added a direct recovery-response assertion for the next run; local success does not close the CI defect.

- Final regression at this checkpoint: 65 backend tests passed, Ruff/mypy and frontend production build passed.


### Implementation-specific learning and operations documentation
- Added actual architecture/data/request/auth/jobs/live/RAG walkthroughs, generated route inventory, permission/threat/security documentation, test strategy/matrix and Windows/Linux/deployment/troubleshooting runbooks. Rewrote README around real capabilities, exact setup, actual screenshots and explicit gaps.
- Learning chapters cover Python/types, validation/transactions, security/tenancy, distributed state, frontend, DSA dry runs, practical exercises, actual code paths and operations. Interview notes provide honest pitches/resume guidance, about 44 substantive backend/frontend/AI/QA/SRE questions with source references, scenarios and live modifications. This is a focused handbook, not the full suggested 150-question curriculum.
- Demo walkthrough uses fresh synthetic registration, real persisted workflows and labeled providers; there is no public shared-password demo account or fabricated production deployment. Documentation links/source references are checked before committing.

- Follow-up Actions 48537184915 again passed eight browser workflows and failed account recovery because no POST response arrived. Added safe form-validity metadata before click; local full recovery passes (6s). Matching Chrome159 download is denied here with managed403; installed Chromium156 remains available. No network policy was bypassed.


### Knowledge revisions and project association (2026-12-10)
- Added migration100, nullable validated project association, batched author metadata and immutable revision records. Current document updates and new snapshots share one transaction/CAS; stale edits do not create history. Legacy upgrade retains only its actually stored current version. History is tenant-authorized, read-only and paginated, including archived documents. Only current nonarchived content participates in retrieval.
- Added frontend project selector, author/update metadata and safe Markdown revision inspector. A browser regression found a stale history cache/selection race; invalidation and disabled selection during save fix it. Native history/project/assistant browser flow passes (4.9s).
- Executed: 69 backend tests pass, Ruff/mypy pass, five frontend tests and production build pass. Empty migration roundtrip and populated legacy snapshot upgrade pass. Actual PostgreSQL migration and concurrency smoke pass: two same-version knowledge edits yield 200/409 and exactly versions2/1. Docker combined browser regression is running; no result claimed yet.

- Final Docker regression at migration100: all nine browser workflows passed (29.7s), including captured-mail recovery, pagination and historical document content. Logical restore rehearsal also passed on the upgraded stack.
- CI efe32df diagnostic exposed an empty required email field after navigation: the test could target the outgoing login Email before the recovery route mounted. Added explicit destination heading/URL postconditions before filling, keeping validity/status assertions. This is deterministic navigation synchronization, not an arbitrary delay or disabled gate.


### Durable assistant requests and end-to-end streaming (2026-12-11)
- Confirmed de3a3fb remote Actions48539612907 is green for backend/frontend/integration; corrected stale resume/matrix entries. Its recorded69 backend/five frontend/nine Docker browser/PG concurrency/restore evidence is preserved.
- Added migration110 and unique workspace/user/key request identities with input fingerprints. Separate conditional stream claim prevents duplicate consumers/provider starts. Progress and partial output persist; finalization and one conversation append commit together. Attempt fences protect cancellation/retry. Stale running attempts require explicit recovery after90 seconds. No broker generation jobs are emitted.
- React uses authenticated NDJSON streaming, progressive safe Markdown, generation state, cancellation, status recovery, explicit retry and request-ID-only sessionStorage. Unchanged failed submissions retain their key. Nginx buffering disabled. Demo is deterministic/labeled; real OpenAI adapter consumes bounded SSE and requires DONE. No paid calls. Legacy /intel/ask remains compatible without the new request-key contract.
- Verification:75 backend tests pass; Ruff and mypy(21 modules) pass; five frontend tests and production build pass. Real PostgreSQL concurrent create/stream claims result in one request/message. All10 then-existing Docker browser cases passed(22.2s); two targeted stream cases pass(6.6s), including a real committed response deliberately lost before the browser receives it. Added the new PostgreSQL smoke to CI; remote result for this checkpoint pending push.
- Tests cover same-key/different-input conflict, private colleague/tenant denial, cancellation versus late completion, retained interrupted partials, fenced retries, provider failure, fragmented mocked external SSE and missing completion marker. Logical upgrade/downgrade tests pass. Cooperative cancellation may wait until a provider chunk/timeout; explicit retry can incur a new call. Retention and per-delta database write performance remain production work.


### Specification audit and next P0 gaps (2026-12-11)
- Confirmed streaming checkpoint31a364d Actions48725336680 green across backend/frontend/integration.
- Added a conservative requirement-group audit covering all25 milestones in SPEC_AUDIT.md with the five requested status labels, evidence and concrete gaps. This is not final sentence-level acceptance; no complete-product claim.
- Closed two P0 verification gaps using actual PostgreSQL: simultaneous owner transfers yield204/403 and preserve one owner; simultaneous reuse of a refresh credential yields200/401 and revokes the session. Added smoke to CI. Synthetic records only; no original data deleted.
- Connected review language/context/external consent, explicit retry consent and remediation-copy feedback. Unchanged failed review submissions retain their key. Provider description reflects configured capability; no fake demo label for real adapters. Six frontend tests and production build pass. New browser language/context job passes(1.6s); existing planning/review browser regression passes(5.6s). Clipboard permission fallback is implemented; dedicated browser clipboard acceptance pending.


### P0 worker termination, sprint progress and stale cancellation (2026-12-11)
- Audit/review checkpoint f9ce5b5 is green in remote Actions48726689300 across all jobs.
- Added actual worker termination smoke: a dedicated child worker consumes a unique synthetic queue and blocks only its Demo.review fixture. After its durable running claim, SIGKILL terminates that exact process. Only the fixture timestamp is aged; actual beat/RabbitMQ/normal worker recover it once with newer version and valid findings. Passed; fixture queue cleaned up, original services/volumes preserved. Added smoke to CI.
- Connected sprint issue/estimate progress using the existing authorized aggregate API and native accessible progress element. Browser scenario creates/starts/completes sprint, assigns issues/estimates through UI, verifies incomplete backlog return and completed scope retention, reloads and checks390px overflow. Passed(3s). Formula: current nonarchived sprint issues; done is complete; completing detaches unfinished issues, so remaining denominator changes.
- Added optional review version on cancellation; current UI supplies it so a delayed old command cannot cancel a newer retry. Bodyless legacy calls retain cancel-current semantics. Enhanced existing retry/late-worker regression covers stale cancellation rejection.
- Full regression75 backend tests, six frontend tests, Ruff/mypy and production build pass. Targeted sprint browser and actual OS-kill smoke pass; next checkpoint remote result pending.


### Assistant content erasure (2026-12-11)
- Added private request-data erasure with attempt invalidation and key/fingerprint tombstones, preventing deleted requests from silently regenerating. Viewers may erase their own data while generation remains write-protected. Conversation deletion clears completed and pending related input/partials in the same transaction.
- An input conversation FK plus a second post-delete sweep closes the concurrent-submit/delete gap: deletion may wait for an inserting FK transaction, so the second statement catches its newly committed request. Actual PostgreSQL concurrency/cleanup smoke passes.
- 78 backend tests pass; targeted assistant/knowledge13 cases, Ruff/mypy and six frontend tests/production build pass. Four targeted Docker browser workflows pass(10.9s), including progressive cancellation/retry, lost completion recovery, request erasure and knowledge/history. New source disables parallel form submission during recovery/erasure. Complete fresh-window browser regression is scheduled before checkpoint.
- Automatic retention/erasure after access revocation and load/batching evaluation remain incomplete; no complete privacy or application release claim.

- Final erasure checkpoint regression:79 backend tests pass(32.67s), Ruff/mypy and six frontend tests/production build pass. All14 Docker Chromium workflows pass(28.8s) after waiting for a fresh registration window; throttles unchanged. Added stale-producer-before-provider-call acceptance and PostgreSQL concurrent submission-versus-delete cleanup. P0 checkpoint5f60166 is confirmed green in remote Actions48727913123; erasure checkpoint remote pending push.

- Recovery hardening: private paginated generation metadata lets users recover after losing browser storage. Detail shows the owned original question/mode before consent; list omits input/partials/fingerprint. Mocked LLM and external embedding tests require both original keyed consent and fresh per-operation confirmation. Canonical input is unchanged; users must create a new key to grant previously absent consent.
- Real-provider SSE now has a60-second total deadline in addition to20-second network timeouts and byte/output limits; heartbeat traffic cannot extend generation indefinitely. Tests use a provider-local clock fixture, never live API calls.
- Final frozen-source full backend regression83 tests passed(27.23s), Ruff/mypy(21 modules) and six frontend tests/build pass. Four current Docker browser scenarios pass(10.5s), including recovery via private history after browser storage loss. Previous full14-case local suite passes; next remote CI will revalidate all14 on this exact checkpoint.

### Interrupted checkpoint recovery (2026-12-11)
- Verified remote1efb905 exactly matches saved assistant/privacy commit; push completed. Replacement environment had only initial commit and no uncommitted changes; fetched/switched to existing branch without rewriting history.
- Actions48732800786 reports green backend/frontend/integration, including browser regression with mail/vector prerequisites. Local collection confirms14 browser workflows. Raw log download is blocked by managed403; no bypass attempted.
- Restored locked dependencies with writable /tmp caches. Six frontend tests and production build pass again on recovered source. Corrected stale top-level continuation/matrix/audit checkpoint details; prior chronological evidence remains historical.
- Fresh recovered-source backend regression:83 passed(40.26s), with one existing Starlette/httpx deprecation warning. This independently confirms the saved83-test checkpoint.

### Reconnect and authorization failure acceptance (2026-12-11)
- Recovered-source documentation checkpoint b9a3eca is green in Actions48749547395.
- Added bounded live-state parsing; malformed frames close the transport and clear stale presence through the existing recovery path. Three real-hook tests verify unchanged-revision resync, reauthentication, heartbeat cleanup, 30-second capped backoff and policy-close terminal state.
- Added deterministic backend lease expiry/viewer typing denial and invalid-control cleanup acceptance. Full86 backend tests pass(78.05s); Ruff/mypy pass. Nine frontend tests and production build pass.
- Expanded the existing two-browser Docker workflow without extra registrations: controlled transport close while offline, durable message sent during downtime, catch-up exactly once on reconnect, then session revocation terminates the live connection. Passed(10.7s;13.4s runner). This is not a packet-loss/load benchmark.
- Fresh Compose startup/migrations succeeded after fixing replacement-checkout host permissions only for nonsecret PostgreSQL initialization directory/SQL and Nginx config. No credentials, application authorization or TLS policy changed. Full14-case exact-source browser regression remains for remote CI; targeted local collaboration case passed.
- Next: private channel ACLs and read cursors, including search/activity/notification authorization, then notification event completeness and durable indexing.

### Private channel authorization (2026-12-11)
- Reconnect checkpoint c0532b2 is green in Actions48750541903.
- Migration120 adds immutable private/public channel scope, explicit current-member grants and channel-scoped activity. Legacy channels remain public. Creator and already-granted administrators manage access; no implicit private read for administrators. Composite membership FK revokes grants on workspace removal and prevents rejoin resurrection. Creator self-removal is rejected; orphan-manager recovery remains absent.
- Shared predicates enforce current grants across REST history/writes, socket snapshots, message search, activity, mentions and retained notification/unread queries. Grant/revoke/message writes serialize on the channel parent lock. The UI creates private channels, grants/removes access and hides the active thread on policy close.
- Actual PostgreSQL smoke passes concurrent grants(one row) and a writer proven blocked by pg_blocking_pids behind revocation, subsequently denied404 with zero persisted messages. Added to CI.
- Frozen-source full90 backend tests pass(61.44s), Ruff/mypy22 modules pass, ten frontend tests/build pass. Migration upgrade/downgrade tests pass; downgrade refuses before schema changes if private content exists. Actionlint passes.
- Current rebuilt Docker two-browser flow passes(19.2s;21.3s runner): offline catch-up, undiscoverable private channel, UI grant/message/revoke, live policy denial/search filtering and whole-session revocation. Initial locator failure was fixed by selecting the accessible combobox role; no authorization assertion was removed. Full14 workflow exact-source remote CI remains pending push. No paid calls.
- Fixed live-frame bound to accommodate the server's maximum escaped Unicode names while retaining a128KiB limit; deterministic maximum-size state regression passes.
- Next: monotonic private user/channel read cursors, then complete remaining notification events and durable indexing; all25-group audit remains partial release acceptance.

### Durable channel read state and permission revalidation (2026-12-11)
- Private-channel checkpoint38a5249 is green in Actions48752164118, including the full browser step.
- Migration130 adds scoped monotonic read watermarks with membership cascade and nonnegative constraint. Authorized users/viewers explicitly mark displayed messages read; channel list shows persistent unread counts excluding own messages. Edits do not create unread events, deleted messages stop counting, delayed/concurrent acknowledgements cannot regress state. Other devices refresh counts within30 seconds; no automatic read claim or load benchmark.
- Channel mutations now hold shared workspace/membership permission rows and revalidate after waiting. Actual PG test exposed stale ORM membership after a blocked removal: populate_existing does not evict a missing row. Explicit fresh-row absence now denies403 before writing. The final smoke proves the writer really blocked via pg_blocking_pids, then verifies no extra message persisted.
- Actual PostgreSQL concurrent grants, revoke-vs-blocked-write, simultaneous first read acknowledgements, delayed older acknowledgement and workspace removal vs blocked writer all pass. Updated the existing CI smoke without adding accounts, preserving production throttles.
- Frozen-source full91 backend tests pass(56.96s), Ruff/mypy22 modules pass, ten frontend tests/build pass. All14 rebuilt Docker Chromium workflows pass(45.8s), including private grant/revoke, unread persistence across reload, offline catch-up, assistant recovery/privacy and existing planning/vector/review workflows. No paid calls.
- Remaining: full notification events/navigation, durable asynchronous indexing, retention/performance, analytics/exports, assistant code UX and broader QA/deployment/learning acceptance. The all25-group audit remains conservative; no product-complete claim.

### Review and continuation checkpoint (2026-12-11)
- Read-state implementation e73405d is pushed; remote Actions48753220221 is confirmed fully green across backend/frontend/integration, including fresh stack/service workflows, isolated backup/restore, configured14-workflow browser step and monitoring. Raw log download remains managed403; this remote assertion uses successful job/step metadata, backed by exact-source local91/ten/all14 evidence.
- Draft PR#1 created against main for review only: https://github.com/sweetsantu05/ai-dev-collab-platform/pull/1. No merge/main changes.
- Replaced accumulated stale continuation fragments with exact current checkpoint/runtime/commands, verified evidence and prioritized next actions. Preserved historical results in this log and TEST_RESULTS.md.
