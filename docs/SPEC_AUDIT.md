# Specification audit — 2026-12-11

Baseline: SPEC.md sections 1–60, with priority order in section 55. Current verification is tracked by exact commit in [RESUME_WORK.md](RESUME_WORK.md). Both hosted checks for the transactional engineering history checkpoint `42a96bc` passed. This is a conservative requirements-group audit, not final release certification. A row covering several clauses applies its status to that group; individual clauses not proven by the cited evidence remain partial. Fine-grained manual QA and nonfunctional acceptance still need expansion before every normative sentence can be called reconciled.

Statuses: VERIFIED means the stated bounded behavior has executed evidence. PARTIALLY_VERIFIED means some acceptance is proven with stated remaining scope. IMPLEMENTED_UNVERIFIED means source exists but the relevant acceptance has not run. NOT_IMPLEMENTED means the requested capability is absent. BLOCKED identifies an external prerequisite, not a euphemism for unfinished code.

Evidence: backend pytest (91 after channel read-cursor acceptance), ten Vitest cases, production TypeScript/Vite build, Docker Chromium regression (14 collected workflows; green remote browser step at1efb905; raw log download blocked by managed403), real PostgreSQL/Redis/broker/vector/tool/recovery/restore smokes. Historical green remote run48539612907 applies to de3a3fb; runs48725336680(31a364d),48726689300(f9ce5b5) and48727913123(5f60166) are confirmed green across all three jobs. Run48732800786(1efb905) is also confirmed green, including the configured14-workflow browser step. No paid calls. Coverage85% belongs to the earlier security measurement and is not a current streaming coverage claim.

## P0 milestones

| Milestone / SPEC | Requirement group | Status | Evidence / gap |
|---|---|---|---|
|1 / 03–10|Existing branch/history, monorepo, locked dependencies and progress artifacts|VERIFIED|Git history/status, backend uv.lock/frontend package-lock, AGENTS/progress/matrix/resume exist|
|1 / 04|Complete persisted preflight inventory|PARTIALLY_VERIFIED|Working environment/build evidence exists; original exhaustive preflight report incomplete|
|1 / 07–10|Modular monolith, readable modules, human-oriented comments and decisions|PARTIALLY_VERIFIED|App modules and architecture/learning docs; full maintainability review pending|
|2 / 11,32|Migrations, FK/unique/check/nullability constraints, UTC, normalized records|PARTIALLY_VERIFIED|SQLite upgrade/downgrade, populated legacy upgrade and actual PostgreSQL migrations; complete data dictionary/index review pending|
|2 / 11,32,39|Safe validation/errors, body limits, versioned API, request IDs, bounded lists|PARTIALLY_VERIFIED|http_security tests pass; channels and some lists still need a complete bound audit|
|2 / 38|Liveness independent of DB; database readiness|VERIFIED|Disposable PostgreSQL rehearsal covers blank/stale/failed migrations, connection refusal, saturated pool and recovery. Readiness requires the bundled Alembic revision and a usable core table.|
|2 / 39,40|Pool exhaustion/capacity, all startup failures and migration failure rehearsal|IMPLEMENTED_UNVERIFIED|Pooling/health exist; representative exhaustion/load/failure rehearsal absent|
|3 / 12|Registration/login/profile/logout, password change and current-session revocation|VERIFIED|Identity API and account browser scenarios|
|3 / 12|Argon2, JWT issuer/audience/expiry/live sessions, rotation/replay, hashed challenges|PARTIALLY_VERIFIED|Identity tests; true PostgreSQL concurrent replay now passes and revokes the session|
|3 / 12,35|Custom header/CORS and production trusted Origin, secure cookie settings|PARTIALLY_VERIFIED|Positive/negative unit cases; production TLS browser deployment unverified|
|3 / 12|Single-use reset, verification, session invalidation, generic forgot result|VERIFIED|Captured-mail reset/sign-in/replay browser and API tests|
|3 / 12|Real email delivery|PARTIALLY_VERIFIED|Migration 230 and SMTP outbox cover verification/reset/invitation with synthetic transport tests. Live SMTP acceptance remains blocked by approved configuration and test inbox; production rejects capture.|
|3 / 12,19|OAuth identity flow/state/PKCE/expiry/revocation|PARTIALLY_VERIFIED|Phase 3 adds mocked GitHub identity linking with one-use state, browser/session binding and PKCE. It does not replace DevCollab login or retain a credential; live link/revocation acceptance remains open.|
|4 / 13|Workspace CRUD/archive/switch, invitations/expiry/cancel, owner/admin/developer/QA/viewer|PARTIALLY_VERIFIED|auth.py, MemberControls/Workspace and six role cases; full browser role matrix missing|
|4 / 13|Ownership transfer/last-owner protection/member removal and escalation denial|PARTIALLY_VERIFIED|Role tests and serialized workspace lock; actual concurrent transfer now preserves exactly one owner|
|4 / 13,37|Nested tenant access, cache/vector/socket/request ownership boundaries|VERIFIED|Work/roles/retrieval/socket/assistant negative cases and PG isolation smoke; status applies to tested routes only|
|5 / 29–31|Responsive shell/sidebar/drawer/workspace/theme/navigation|PARTIALLY_VERIFIED|App.tsx and six-width overflow/palette tests; all-screen manual audit pending|
|5 / 29,30|Branded landing, dedicated My Work, rich breadcrumb/profile menus, Not Found/Unauthorized views|PARTIALLY_VERIFIED|Landing and workspace shell are implemented. My Work passes the scoped API and native Chromium regression. Dedicated unauthorized handling and exhaustive route acceptance remain open.|
|5 / 30|Typed client, coordinated refresh, logout cleanup, loading/error/success forms|VERIFIED|api.ts and frontend form/browser regressions|
|6 / 14,15|Projects/issues/comments/assignment/labels/types/priority/dates/estimates/archive persistence|PARTIALLY_VERIFIED|work.py, schemas and API/browser tests; full field-specific browser matrix pending|
|6 / 15|Parents/subtasks, dependency cycle/self/foreign checks and stale-write conflicts|PARTIALLY_VERIFIED|Server validation/graph tests and PG issue races; dedicated subtask/dependency UI limited|
|6 / 14|Project repository/document/analytics views and project member policies|PARTIALLY_VERIFIED|Project overview manages direct repository associations and lists active issue references. API and Chromium tests cover link and disconnect behavior. The project-filtered knowledge library is available. Dedicated project analytics and project member policies remain open.|
|7 / 16|Persistent drag/keyboard movement, optimistic rollback, relative anchors/rebalance|VERIFIED|Board ordering API/PG race and browser rollback/reload tests; touch-specific acceptance separate|
|7 / 15,16|Server filtering/pagination/page counts and backlog|VERIFIED|54-issue browser pagination plus API bounded queries; offset shifts documented|
|7 / 16,27|Sprint create/start/complete, invalid transitions, incomplete return and estimates|PARTIALLY_VERIFIED|API sprint lifecycle/estimate aggregate; full create/assign/start/complete/progress/mobile browser acceptance now passes|
|7 / 16|Burndown or equivalent accessible progress visualization|PARTIALLY_VERIFIED|Native accessible issue progress and estimate counts now connect to stored API and pass browser lifecycle/mobile acceptance; historical burndown absent|
|7 / 27|Truthful dashboard aggregates and date filtering|PARTIALLY_VERIFIED|work.dashboard and cache tests; full requested analytics below remain absent|
|8 / 33|Redis cache-aside, tenant/user/revision key, TTL/invalidation, SQL fallback|VERIFIED|test_cache and actual TTL/outage scripts; no security bypass on outage|
|8 / 33|Redis rate/presence/pubsub and stampede prevention|PARTIALLY_VERIFIED|Rate/presence deliberately use SQL; cross-process SQL snapshots work, Redis pubsub/stampede coordination absent|
|8 / 34|RabbitMQ/Celery durable review state and broker-failure handling|VERIFIED|verify_worker and intel regression|
|8 / 34|Bounded beat recovery/version fencing/cancellation/retry|PARTIALLY_VERIFIED|Reconciliation and abandoned-state smoke; actual dedicated-worker SIGKILL recovery now passes; broad termination/load matrix remains|
|8 / 34|Async sync/index/embed jobs, dead letters, resource budgets, jitter policy|NOT_IMPLEMENTED|Index/embed are bounded synchronous paths; review recovery uses a fixed schedule/budget|
|9 / 20,21|Demo rules, structured finding validation/evidence uncertainty, finding resolve/dismiss/filter|VERIFIED|Provider/intel tests and review browser scenario; demo rule is intentionally narrow|
|9 / 21|Review language/context selection, remediation clipboard, external consent in UI|PARTIALLY_VERIFIED|Language/context/consent submission and explicit retry consent implemented; unit payload/retry-key checks and actual demo job browser pass; clipboard feedback has source but its dedicated acceptance is pending|
|9 / 21|Retry/cancel/review history/job status and duplicate submission key|PARTIALLY_VERIFIED|Backend fencing and controls exist; broader browser cancellation/crash acceptance missing|
|9 / 20|Configured OpenAI completion/review/embedding adapters|IMPLEMENTED_UNVERIFIED|Mocked malformed/timeout/shape boundaries; no live provider test|
|9 / 20|Live paid-provider acceptance|BLOCKED|Paid calls prohibited in this execution; configuration/consent needed for separately authorized evaluation|
|10 / 45,46|Clean Compose/migrate, private env generation, named volumes/internal networking|VERIFIED|Remote de3a3fb integration and preserved local stack workflows|
|10 / 47|Pinned least-privilege locked lint/type/unit/build/service/browser/security CI|VERIFIED|Green de3a3fb run; subsequent commits require their own result|
|10 / 47|ESLint, formatting gates, coverage artifact and container scanning|PARTIALLY_VERIFIED|Ruff, type checks, dependency audits, Gitleaks and backend coverage artifact are configured. Dedicated formatting, ESLint and container scanning remain open.|
|10 / 46|Reproducible unified demo seed with idempotent synthetic accounts/history|NOT_IMPLEMENTED|Tests create isolated fixtures; demo guide uses fresh registration, no unified seed command|

## P1 milestones

| Milestone / SPEC | Requirement group | Status | Evidence / gap |
|---|---|---|---|
|11 / 17|Workspace/project channels, persistent paginated messages, edit/delete/mentions|PARTIALLY_VERIFIED|API and two-user browser exchange; project-channel browser and full pagination UI acceptance pending|
|11 / 17|Socket bearer first frame, bounded frames/rate, current tenant/session checks|VERIFIED|collab_socket tests incl revocation and nested tenant mismatch|
|11 / 17|Presence leases, typing, heartbeat/revision resync/reconnect backoff|PARTIALLY_VERIFIED|SQL leases and socket/browser cases; controlled offline/transport-close reconnect/catch-up and live revocation browser pass; lease expiry/viewer typing/control cleanup tests pass; representative packet-loss/load remains pending|
|11 / 17|Per-channel unread/read cursor state|PARTIALLY_VERIFIED|Migration130, monotonic scoped SQL upsert, own-message exclusion and explicit displayed-message acknowledgement implemented; API tests, actual concurrent/delayed PG acknowledgements and unread-state browser reload pass. Full91 backend/ten frontend/build/all14 current Docker browser workflows pass; representative large-channel load remains unverified.|
|11 / 17|Private per-channel membership/access management|VERIFIED|Explicit grants govern history and feeds. Migration 180 adds management transfer and recovery by current write-capable grantees. API tests cover departure, downgrade, ownership transfer and denied recovery. PostgreSQL verifies concurrent recovery and blocked-writer revocation. Broader runtime loads are tracked separately.|
|12 / 18|Persistent notices/preferences/unread/read/read-all/idempotency/scoping|VERIFIED|Collaboration API and two-browser unread/reload cases|
|12 / 18|Every requested invitation/comment/subscribed-status/repo/sprint event and navigation link|PARTIALLY_VERIFIED|Verified invitations, assignment, mention, comment, status subscription, review outcomes, sprint and repository sync notices exist. Payload and target visibility are scoped. A workspace notice socket now signals non-channel unread/revision changes and passes focused API/browser checks; representative connection load and all-event QA remain open.|
|13 / 19|Fixture/public/configured read-only repositories, metadata/branches/commits/PR browsing|PARTIALLY_VERIFIED|Fixtures/mocked configured API and browser repository flow; live private behavior not tested|
|13 / 19|Signed webhook signature/replay identity and sync-required marker|VERIFIED|GitHub integration signed fixtures; no raw payload persistence|
|13 / 19|OAuth/PKCE, encrypted user tokens and expiry lifecycle|PARTIALLY_VERIFIED|Mocked identity link uses state/PKCE and discards the token. An optional per-repository read credential is encrypted, scoped, expiring and locally revocable. GitHub App installation flow and live expiry/revocation acceptance remain open.|
|13 / 19|Live private/revoked/renamed/rate-limit behavior|BLOCKED|No authorized real integration credentials used; safe fixture coverage available|
|13 / 19|Issue↔commit/PR links and API pagination/backoff/sync summaries|PARTIALLY_VERIFIED|Issue links use connected snapshots. Provider browsing covers up to three pages per list, one transient retry, throttle hints and sync status. Bounded PR draft analysis has scoped citations, consent and synthetic API/browser coverage. Larger repositories and authorized live integrations remain open.|
|14 / 23|Immutable approved branch/commit acquisition, exclusions/size/secret checks/chunks|VERIFIED|github_routes/retrieval tests and indexed fixture browser flow|
|14 / 23|Atomic replacement/disconnect stale source/vector cleanup|VERIFIED|API/browser/actual vector cleanup tests|
|14 / 23,34|Durable indexing progress/cancel/retry and large incremental reindexing|PARTIALLY_VERIFIED|Durable background jobs, progress, cancel/retry and PostgreSQL/RabbitMQ worker crash recovery verified on fixtures. Unchanged snapshots preserve the current index. Changed snapshots still use bounded atomic whole replacement.|
|15 / 23|pgvector scope/model/dimension/finiteness and source-grounded vector retrieval|VERIFIED|Actual pgvector smoke/browser and mocked validation; scope is infrastructure behavior|
|15 / 23|Semantic quality/live embeddings/large-scale vector index benchmark|BLOCKED|No paid calls; deterministic hash vectors explicitly do not prove relevance|
|15 / 23|Keyword fallback/citations/uncertainty/context bounds|VERIFIED|retrieval.py/knowledge/vector fixtures; bounded candidate recall limitation documented|
|16 / 22|Private conversation history/title/delete and safe Markdown/source references|VERIFIED|Knowledge API/browser privacy and safe Markdown test|
|16 / 22|Durable request key, atomic stream claim/message finalization, cancel/retry/recover|VERIFIED|New assistant tests/PG race/stream browser/lost completion response; legacy ask excluded|
|16 / 20,22|Actual progressive demo and configured SSE adapter|PARTIALLY_VERIFIED|Browser progressive/cancel/retry and mocked fragmented SSE pass; external live streaming remains blocked|
|16 / 22|Syntax highlighting, copy-code, complete developer capability evaluation corpus|PARTIALLY_VERIFIED|Markdown rendering and code copy are implemented. Syntax highlighting and a full specialized evaluation corpus remain open.|
|16 / 25|Knowledge create/edit/archive/tags/project links/author/time/history/current-only retrieval|VERIFIED|KB tests, populated migration100 backfill, PG edit race, browser history flow|
|16 / 37,40|Assistant retention, purge/erasure and stream load/batching budgets|PARTIALLY_VERIFIED|Explicit request erasure and conversation cleanup/tombstones pass unit/PG/browser checks; opt-in terminal payload redaction and expiry sweeps pass backend tests; post-revocation erasure policy and load/batching remain incomplete|
|17 / 26|Grouped tenant search/palette/debounce/cancel/focus/keyboard/deep links|VERIFIED|Search API/browser and overview/dialog axe checks|
|17 / 28|User data export and dedicated authorized diagnostic/admin audit views|PARTIALLY_VERIFIED|Manager CSV/JSON reports and audit diagnostics pass scoped API/browser tests. Broader personal export, audit history and operational coverage remain open.|
|17 / 27|Completion trends/cycle time/PR analytics/AI usage/resolution metrics|PARTIALLY_VERIFIED|Date/project filters and recorded UTC issue, sprint and finding history pass fixture tests. Older history is not inferred. Live provider and fuller historical PR/AI metrics remain open.|
|18 / 29–31|Visual tokens/light-dark/mobile and core keyboard controls|PARTIALLY_VERIFIED|Actual screenshots/six widths; all-screen contrast/heading/touch review pending|
|18 / 30|Dirty-form warnings, broad skeleton/toast/tooltips/clipboard feedback|PARTIALLY_VERIFIED|Form errors/busy/confirmation and error boundary exist; full requested interaction system incomplete|
|18 / 31|Full WCAG2.2AA and assistive-technology evaluation|IMPLEMENTED_UNVERIFIED|Scoped accessible controls exist; full conformance not established|

## P2 milestones

| Milestone / SPEC | Requirement group | Status | Evidence / gap |
|---|---|---|---|
|19 / 24|Allowlisted one-call scoped read/draft tools, private expiring preview/explicit atomic confirm|VERIFIED|Tool API/browser and actual concurrent confirm smoke|
|19 / 24|PR summary/doc draft tools, autonomous provider-selected bounded tool orchestration|PARTIALLY_VERIFIED|A separate read-only PR analysis endpoint gives cited summary, test ideas and draft findings on bounded authorized diffs. The controlled tool registry still lacks autonomous orchestration and document drafts.|
|20 / 34,39|Bounded reconciliation/version fences/broker outage/partial assistant recovery|VERIFIED|Intel/assistant tests and real scheduled abandoned-state recovery|
|20 / 34,39|OS-killed worker, DB pool exhaustion, migrations under failure, queue dead-letter rehearsal|IMPLEMENTED_UNVERIFIED|Some recovery mechanisms exist; dedicated worker SIGKILL now passes; pool/migration/dead-letter acceptances remain unexecuted|
|21 / 38|Safe structured logs/request IDs, protected HTTP/job metrics/config/alerts/dashboard|VERIFIED|HTTP tests, config/provisioning and remote integration monitoring check|
|21 / 38|Local managed Grafana datasource query|BLOCKED|Observed upstream403; preserve proxy restrictions. Remote success does not remove local blocker|
|21 / 38|AI usage/latency, WS/cache/worker duration metrics, SLO/incident acceptance|PARTIALLY_VERIFIED|HTTP/job gauges and runbooks exist; complete metrics and alert-routing/SLO validation absent|
|22 / 35–40|Safe defaults/headers/body errors/tenant/rate/source/provider validation and scans|PARTIALLY_VERIFIED|Executed scoped negative checks, dependency/secret scans; comprehensive threat-by-threat test map incomplete|
|22 / 40|Representative latency/throughput/memory/large-source/load benchmark|NOT_IMPLEMENTED|No measured capacity claims; bounds/caching/lazy knowledge chunk implemented|
|22 / 36,37|Secret exclusion/consent/data minimization and derived source cleanup|PARTIALLY_VERIFIED|Controls/tests exist; comprehensive sensitive-data detection/retention/erasure not proven|
|23 / 41–44|Backend/frontend/PG/browser isolated regression and failure artifacts|PARTIALLY_VERIFIED|Current executed evidence above; many requested frontend unit/manual QA cases still missing|
|23 / 44|Complete manual test-case matrix and detailed defect log for every acceptance|NOT_IMPLEMENTED|Strategy/results/matrix and chronological defect notes exist; specified full QA format incomplete|
|24 / 48,49|Actual architecture/API/security/test/Windows/Linux/deployment/backup docs|PARTIALLY_VERIFIED|Focused documents exist; complete data dictionary/index map and production rehearsal gaps|
|24 / 48|Private separate-target logical restore|VERIFIED|verify_backup_restore executed; source DB/volumes preserved|
|24 / 48|Production encrypted off-host/PITR, deployment/rollback/TLS/alerting rehearsal|IMPLEMENTED_UNVERIFIED|Procedures exist; no production deployment or RPO/RTO certification|
|24 / 50|Learning fundamentals, actual source walkthroughs, exercises/DSA/trade-offs|PARTIALLY_VERIFIED|Focused chapters and actual symbols; full suggested per-concept17-part depth not complete|
|25 / 51–54|Honest pitches/resume/architecture discussion/mock interviews/demo guide/screenshots|PARTIALLY_VERIFIED|~44 substantial prompts, exercises and real screenshots; suggested150+ curriculum and all-page demo incomplete|
|25 / 57,58|Final all-requirement acceptance, final report/draft PR|NOT_IMPLEMENTED|This audit identifies remaining work; no complete-product release claim|

## Next priority from this audit

Priority P0 gaps include broader role-based browser acceptance and representative production resource limits. Priority P1 gaps include large repository indexing, project-scoped assistant context, non-channel push notices and external integration acceptance. See [RESUME_WORK.md](RESUME_WORK.md) for the latest exact-SHA evidence.

The dedicated My Work page required by section 29 is implemented. The tenant and assignment filters, archive handling, and pagination have backend regression coverage. Chromium verified desktop light and 320 px dark on a migrated SQLite test stack. See the latest resume checkpoint for PostgreSQL/CI status. The broader route and interaction acceptance remains partial.

Section 18 review notifications are partially verified. The existing review outcome key deduplicates status notices. A bounded workspace and recipient scoped lookup provides links for current review records. The API and browser regression cover completion, initial broker failure, duplicate submission, destination deletion, and opening a completed review. Remaining event families and full acceptance remain open.
