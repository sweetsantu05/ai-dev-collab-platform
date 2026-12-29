# Development progress

### Phase 3 encrypted repository credentials (current local checkpoint)

Added `github_credentials` migration 210, Fernet encryption with externally supplied key IDs, manager-only create/replace/revoke/disconnect, public credential status, a dry-run-first rewrap script and synthetic negative tests. The fixed GitHub read routes and source indexing use only the selected repository credential after current expiry/revocation/key checks; failed refreshes keep prior snapshots. Existing configured/public/fixture modes and project associations remain. Focused GitHub/indexing tests 20/20, full backend 159/159 at 91% coverage, Ruff/mypy, Alembic SQLite upgrade and Compose config pass. No live token or GitHub request. See [credential lifecycle](integrations/GITHUB_CREDENTIALS.md). Await OAuth exact-SHA CI before pushing this independent milestone; authorized discovery and UI remain.

### Phase 3 GitHub identity link (current local checkpoint)

Added `backend/app/github_oauth.py`, migration 200, synthetic OAuth contract tests and `docs/integrations/GITHUB_AUTHORIZATION.md`. Initiation binds a one-time state to a callback-path HttpOnly cookie and current DevCollab session; S256 PKCE and a fixed callback protect the code exchange. The callback consumes state before a bounded GitHub request, fetches stable `/user.id` without trusting email, rejects nonempty scopes, and stores no access token. A unique provider ID prevents account-link conflicts; reconnect and local unlink are user-scoped. Existing configured repository access remains separate. Focused backend 30/30, full backend 156/156 with 91% coverage, Ruff, mypy, disposable SQLite migration and Compose config pass. Live identity access and repository grant acceptance remain open. Check exact-SHA CI after the preceding scan correction clears.

### Phase 3 external integrations architecture audit

Stacked `feature/external-integrations` on verified Phase 2 SHA `8c5165a`; Phase 1/2 PRs remain unmerged. `docs/integrations/INTEGRATION_ARCHITECTURE.md` traces the existing GitHub connection/token allowlist, signed webhook, fenced repository index job, workspace notices, account challenge and synthetic capture paths. It distinguishes implemented foundations from OAuth/App authorization, encrypted per-connection credentials, incremental manifests, durable webhook processing and SMTP outbox gaps. The focused GitHub, indexing, notification and identity baseline passed 28/28 tests; `git diff --check` passed. No external credential or live provider was used. Continue with official GitHub protocol review and a mocked identity-linking contract; record exact-SHA CI after this audit commit.

Audit `cf41b21` passed backend/frontend hosted checks; integration stopped at the history scan because Gitleaks treated a checklist phrase about key metadata as a generic API key. The first exception `f6bcfad` used newer syntax than CI's v8.24.3. The second `5694bf6` used compatible syntax but the scanner container lacked the repository config. The workflow now mounts `.gitleaks.toml` read-only and passes `--config` explicitly. The pinned binary, complete patch-history input and default rules remain; the pinned local scan passes with that exact config. Publish and verify the workflow correction before the OAuth checkpoint.

### Phase 2 AI engineering handbook (current local checkpoint)

Added [AI engineering handbook](learning/AI_ENGINEERING_HANDBOOK.md) with two diagrams based on current source, a code-linked concept table, four product walkthroughs and 40 interview Q&As. It covers models, tokens, RAG, vectors, citations, agents, safety, durability, evaluation and observability with concrete limits and trade-offs. Documentation paths and whitespace were checked. No runtime code changed.

### Phase 2 AI studio status and browser fixture correction (current local checkpoint)

The assistant provider badge uses the capabilities API, and controlled-tool forms display real pending/result states and preserve selected context. Frontend 13/13 and build pass. Three local Chromium knowledge/tool journeys pass, with mobile width and axe checks; captures were inspected. The prior review-to-draft exact SHA failed both hosted browser runs at initial workspace registration after 15 other synthetic registrations exhausted the unchanged five-minute rate budget. The two tool tests now share one account but keep separate workspaces and all assertions; fix `84a451d` is pushed and awaiting hosted integration. See [AI frontend experience](ai/AI_FRONTEND_EXPERIENCE.md).

### Phase 2 AI security review (current local checkpoint)

Documented tenant/project scope, provider consent, source instructions, bounded tools, previews, citations, output rendering, retention and metrics trust boundaries in [AI security review](ai/AI_SECURITY_REVIEW.md). A new agent test confirms no external proposal call occurs without consent or after a detected secret, and injected retrieved text remains data outside the planner prompt. Focused agent tests pass 4/4; full backend 151/151, Ruff and mypy pass. Hosted checks remain. Heuristic secret detection and semantic groundedness still require separate evaluation.

### Phase 2 durable assistant active-request cap (current local checkpoint)

Added a configurable 1–20 active generation limit, default 8, for queued/running assistant requests per user. Admission and retry count under a PostgreSQL user-row lock; duplicate submission keys can replay without consuming capacity. The synthetic two-slot test covers rejection, replay, cancellation and retry once capacity opens. The focused assistant suite passes 22/22, full backend 150/150, Ruff and mypy pass. Hosted checks remain. See [request reliability](ai/REQUEST_RELIABILITY.md).

### Phase 2 AI metrics (current local checkpoint)

The authenticated Prometheus export now measures durable assistant states, retrieval mode/scope latency, one-step planner time and outcomes, preview confirmation outcomes, OpenAI completion/stream duration and synchronous embedding duration. Labels use fixed values and omit user/source/project IDs and prompt contents. Synthetic API evaluation checks metric presence and query/ID exclusion; provider transport tests check timing samples. The first full run exposed a metric wrapper reading the simulated stream deadline clock; a separate performance clock fixed it without changing the deadline assertion. Final full backend 149/149, focused 42/42, Ruff and mypy pass; hosted checks remain. See [AI observability](ai/AI_OBSERVABILITY.md).

### Phase 2 review finding to issue draft (current local checkpoint)

The existing review card can populate the controlled issue form with its visible title, severity, evidence and remediation. Only roles allowed to draft see the shortcut; selecting a project, previewing and explicit confirmation still use the existing server permission boundary. The full workspace Chromium journey passes prefill, preview and discard as well as its earlier review, mobile and axe checks. Frontend 13/13 and build pass. See [developer workflows](ai/DEVELOPER_WORKFLOWS.md). This is one workflow within the broader productivity milestone.

### Phase 2 synthetic AI evaluation (current local checkpoint)

Added `backend/evaluation/corpus.json` and an isolated API evaluation test for synthetic repository files, knowledge documents, nine retrieval cases and three agent tasks. It measures recall@5, precision@5, MRR@5, tool selection and local API latency while asserting scope isolation, no answerable fallback for missing context, prompt-injection data boundaries, citation validity and no issue before confirmation. The focused run passed with recall 1.000, precision 0.958, MRR 1.000, tool selection 3/3 and p95 51.5 ms; see [evaluation notes](ai/AI_EVALUATION.md). Full backend 149/149, Ruff and mypy pass; hosted checks remain. Live model quality is an explicit separate gate.

### Phase 2 controlled one-step agent (current local checkpoint)

The agent endpoint requests one structured tool proposal, validates it against the current controlled-tool schemas and selected project, and executes one server-authorized call. Issue drafting remains preview plus explicit confirmation. The intelligence panel provides a one-step task form with per-request external consent. Synthetic tests cover one-call search and preview, project/role isolation, malformed proposals and idempotent confirmation; see [controlled agents](ai/CONTROLLED_AGENTS.md). Full backend 148/148, Ruff, mypy, frontend 13/13 and build pass. Two focused local Chromium tool journeys pass, including 390 px width and full-page axe; desktop and mobile captures were inspected. Hosted checks remain.

### Phase 2 review evidence validation (current local checkpoint)

External review findings now require exact source evidence, clear unsupported line claims and deduplicate repeated observations. The existing review page surfaces category, confidence, evidence and remediation. The durable queue, version fencing, retry, cancel and recovery paths remain unchanged. Focused review tests 29/29, full backend 144/144, Ruff, CI-style mypy, frontend 12/12 and build pass. Hosted checks remain. See [review evidence](ai/REVIEW_EVIDENCE.md).

### Phase 2 verified citation references (current local checkpoint)

Completed synchronous and durable answers now resolve numeric citations to the actual retrieved source IDs. Unsupported citations fail safely without a completed conversation message. Workspace sources are rechecked during durable streaming, so archival/deletion stops an in-flight answer. The UI marks verified cited sources and renders model supplied links as plain text. Synthetic tests cover valid/invalid references, rejected persistence, in-flight archival and non-clickable links; see [citation notes](ai/GROUNDED_CITATIONS.md) for the transient partial-output limitation. Full backend 143/143, Ruff, CI-style mypy, frontend 12/12 and build pass locally. Hybrid exact-SHA checks are pending before this citation slice is pushed.

### Phase 2 bounded hybrid retrieval (current local checkpoint)

Hybrid mode combines at most ten keyword and five vector results with reciprocal rank fusion and stable source-ID deduplication, returning at most five sources. The assistant carries mode, source context and external consent across durable retry/recovery; the UI offers hybrid only with vectors configured. Unit tests cover ranking/scope and a consent test covers hybrid recovery. The PostgreSQL script checks linked, unrelated and unlinked project retrieval without changing its existing vector lifecycle assertions. Focused backend 28/28, full backend 140/140, Ruff, CI-style mypy, frontend 11/11 and build pass. See [hybrid retrieval](ai/HYBRID_SEARCH.md). Await corrected previous-head CI before pushing.

### Phase 2 context selector mobile correction (current local checkpoint)

The `79a54e6` hosted backend/frontend jobs and durable integration checks passed, but both integration runs failed when the assistant page measured 593 px at a 390 px viewport. A long nonwrapping context hint and the old composer column sizing caused the overflow. The composer now uses bounded two-column controls on larger screens and one column on mobile, with wrapping hints and shrinking selects. The focused knowledge Chromium workflow passes locally with added project/document mode width checks, its existing full-page axe scan, and the original conversation assertions. The full-page mobile capture was inspected. Frontend 11/11 and build pass. Verify the corrected hosted run before accepting this checkpoint.

### Phase 2 source-aware ingestion (current local checkpoint)

The repository indexer now chunks eligible Markdown at headings and common code at declarations while retaining bounded chunk length and original line ranges. Format version 2 forces same-commit refresh of older chunks. Source results include a language hint, and project vector search with no associated repositories returns empty without invoking an external embedding provider. Existing durable indexing and vector storage paths are reused. Focused tests for boundaries, format upgrade, vector guard, fixture indexing and durable jobs passed 19/19; full backend 138/138, Ruff and CI-style mypy passed. Exact-SHA hosted checks remain for this checkpoint. See [source-aware ingestion](ai/SOURCE_AWARE_INGESTION.md).

### Phase 2 project-scoped assistant (current local checkpoint)

Added workspace, project, repository and selected-document contexts to synchronous and durable assistant requests. Both keyword and vector source retrieval honor current direct project/repository associations; project keyword search also includes its issues and sprints. Prompt history is limited to turns in the same context. The durable stream rechecks project/source access during each delta and before completion. The composer uses the real project, repository and document lists. Synthetic tests cover unrelated projects, repository association changes, a foreign project, selected sources, archived documents and context-separated history. The project-only commit `5c035be` passed backend CI; its frontend job failed on a test double that returned non-array projects. The selector now guards that response. Complete backend 135/135, Ruff, CI-style mypy, frontend 11/11 and build pass locally. Check exact-SHA CI after the next push. See [assistant context](ai/PROJECT_ASSISTANT_CONTEXT.md). Remaining Phase 2 work includes stronger RAG evidence, controlled agent orchestration and evaluation; no external calls were made.

### Phase 2 bounded provider contract (current local checkpoint)

Strengthened `ai_provider.OpenAI` without changing the durable assistant API. Configured model and output token bounds are checked before sending source data. Completion honors short numeric `Retry-After` hints and makes at most three attempts only on explicit 429/502/503/504 responses; long hints, malformed payloads and timeouts fail safely without replay. Streaming normalizes malformed frames/timeouts and closes upstream transport on generator cancellation. The defaults and consent rules remain unchanged. Mocked tests cover success, rate hints, invalid config/output, response size, timeout, malformed SSE and cancellation. The full backend suite passed 130/130 before the final test-only addition; the final provider-validation file passed 24/24 afterward. Ruff and mypy passed. Frontend 11/11 and build passed. No provider key or live request was used. See [provider configuration](ai/PROVIDER_CONFIGURATION.md).

### Phase 2 AI architecture audit (current)

Created `feature/advanced-ai-intelligence` from `2a36aa6`, the unmerged but green Phase 1 implementation head. Draft PR #2 remains open; `main` is unchanged. The [Phase 2 architecture audit](ai/AI_ARCHITECTURE_AUDIT.md) traces current backend/frontend AI paths, verification, trust boundaries and gaps. Existing durable streaming, bounded snapshot ingestion, consent, vector-space filtering, versioned review jobs and confirmed tool previews are reusable. Project-scoped retrieval, provider usage/error contracts, citation validation and model-selected bounded tools remain open. No live provider was called. The focused assistant/review/provider/embedding/tool regression passed 33/33 locally in 10.41 seconds.

### Premium frontend v2 board theme contrast (current)

Hosted `947f499` PR run `51525591796` passed all jobs, including 15 Chromium workflows. Its push run `51525583765` failed only the workspace browser workflow at the dark-theme axe scan: the lane label was measured at 3.24:1 against an intermediate animated lane background. Removed that background-color transition so the surface and text switch together; border and shadow motion remain. The existing workspace journey passed twice locally after the correction, covering its board, issue editor, dependency, theme and mobile assertions. TypeScript/Vite build passed. This is a theme contrast fix; no backend or permission behavior changed.

### Premium frontend v2 collaboration revocation recovery (current)

The tablet shell exact SHA `f13fc9a` passed hosted push `51524084371`. Its PR run `51524095200` failed only the collaboration browser case at the recipient's five-second private-channel revocation status wait; the other 14 browser cases and backend/frontend jobs passed. The socket checks access on a two-second poll, while the channel list can refresh independently every 30 seconds. When the selected private channel disappears first, the UI had silently selected the public fallback. It now shows the generic unavailable status for an explicitly selected missing channel, without exposing the private title or message. The browser case now asserts DELETE 204 and recipient REST 404 before waiting up to 15 seconds for the same status, then verifies the private text is absent and a stale deep link shows only the generic state. Retries remain zero and all prior access/search checks remain. Local focused collaboration Chromium and 11 unit tests/build pass. No backend change.

The status now sits in a shared, padded conversation empty state with a generic heading and next action. A [390 px dark capture](assets/liquid/premium-v2-after/private-channel-unavailable-dark-390.png) was reviewed; full-page axe and width checks pass. The focused collaboration browser journey passed again with the new heading and screenshot assertions. No private identifier or message appears in the unavailable state.

### Premium frontend v2 issue editor grouping (current)

The issue drawer keeps its existing versioned PATCH form and all fields, grouping Status/Priority in a compact Workflow fieldset and Type/Labels/Estimate/Due date/Assignee/Sprint in Planning details. Both groups have legends for screen readers; the 320 px layout places planning fields in one column. Synthetic real-API [320 light, 390 dark and 1440 light captures](assets/liquid/premium-v2-after/) passed full-page axe and width checks. The existing workspace browser journey passed its issue save, markdown safety, dependency, focus restoration and mobile accessibility assertions, with checks for both named groups. The sprint touch journey passed its status persistence and new keyboard focus clearance above the mobile dock. Command-palette navigation passed at all ten requested widths. Unit tests passed 11/11; the production build passed. Deferred Projects CSS is 15.39 kB/3.39 kB gzip and JS 42.74 kB/10.42 kB gzip. No backend or concurrency change.

### Premium frontend v2 tablet shell (current)

The existing tablet sidebar now uses a fluid 188–220 px width and reduced gap/padding at 768–1100 px, retaining navigation labels and the compact preference. A real API synthetic project fixture produced four inspected [light/dark 768/1024 px captures](assets/liquid/premium-v2-after/). All four had zero full-page axe violations, horizontal overflow or clipped navigation links. At 768 px the rail measured 188 px and the main region 529 px. The existing command-palette/browser navigation journey passed with an added tablet geometry assertion; all 11 unit tests and the TypeScript/Vite build passed. Main CSS measured 37.56 kB/8.49 kB gzip; main JS stayed 322.86 kB/102.20 kB gzip. No backend or permission changes.

### Premium frontend v2 disabled control clarity (current)

The shared disabled button style now uses semantic muted foreground and solid alternate surface colors instead of reducing the whole control to 55% opacity. This keeps disabled labels readable in both themes without changing HTML disabled behavior. The repository's Generate embeddings button has a visible reason based on the actual index, vector storage and provider capability state, referenced by `aria-describedby`. The existing synthetic repository Chromium journey passed in 24.0 seconds with index/search/citation, association, disconnect, stale-link, light/dark axe and 390 px width assertions; it now verifies capability-dependent enablement. Focused collaboration and 54-issue pagination browser journeys also passed in 34.8 and 20.9 seconds, covering affected disabled controls and preserving their original security and paging assertions. Reviewed full [desktop light](assets/liquid/premium-v2-after/repository-disabled-light-1440.png) and [mobile dark](assets/liquid/premium-v2-after/repository-disabled-dark-390.png) captures. The 11 frontend unit tests and production build passed. Main CSS measured 37.46 kB/8.45 kB gzip; repository JS 11.89 kB/3.80 kB gzip. No backend or consent behavior changed. The preceding state-correction push run `51521623833` passed; PR run `51521631711` failed in the repository browser test because it read the connection list before the connect POST completed. The test now asserts that 201 response before reading the list, while retaining all prior behavior/security assertions; focused local rerun passed in 24.3 seconds.

### Premium frontend v2 state accessibility correction (current)

The new baseline audit identified three structural state findings. Added a page-level main and heading for initial loading, a visible heading for workspace pending/error states, and changed the first-workspace setup preview from a nested complementary landmark to a named section. Existing status announcements, retry behavior and API authorization remain. The reproducible synthetic state script now creates its own authenticated fixture instead of depending on an expiring saved cookie; its after run covered five states at 390 px with no axe findings or page overflow. The existing account Chromium journey passed with pending and failure axe checks plus retry recovery; the full workspace journey passed with first-workspace axe. The frontend unit suite passed 11/11 and production build passed. Baseline main JS was 322.52 kB/102.13 kB gzip; this checkpoint measured 322.86 kB/102.21 kB gzip. No backend code or security control changed.

### Premium frontend v2 baseline audit (current)

Confirmed `origin/main` at PR #1 merge `0bf099eea3d1d19109822e7adf9580ee2f7b140f`; its push Actions run `51338858648` passed. Created `feature/premium-frontend-v2` from that commit and preserved the old branch. A fresh migrated synthetic SQLite fixture supported 162 route/theme/width screenshots and four additional states. The normal sweep found zero page overflow, broken images, page errors or axe violations. The state sweep found a nested complementary landmark in the first-workspace view, missing main/heading in loading, and missing heading in workspace error. Reviewed representative public, dashboard, project, board, drawer, assistant, repository and analytics captures. Production frontend build passed, all 11 unit tests passed, and the focused landing Chromium journey passed. A three-trial local Vite timing sample and build sizes are recorded in [the v2 audit](testing/PREMIUM_FRONTEND_V2_AUDIT.md). No application API or security changes in this audit checkpoint. Audit SHA `c384e1a` passed hosted push `51520544755` and PR `51520576578` runs.

### Aurora compact issue filters (2026-12-23)

Collapsed advanced issue controls at widths up to 760px while retaining visible search and an active-filter count. The toggle exposes its panel relationship and expanded state to assistive technology. Existing filters, pagination, query semantics and desktop controls are unchanged. The native Chromium 54-issue pagination test passed in 49.2 seconds after checking a selected urgent filter through mobile collapse/expand and desktop restoration; the test retained its original search and page-boundary assertions. A first attempt was interrupted by stopped local development listeners; restarting the existing services resolved it. The frontend unit suite passed 11/11. The 390px light collapsed and expanded captures had no horizontal page overflow or scoped axe violations. Light/dark screenshots were reviewed. The production build passed. No backend or authorization changes. Wider filter combinations and physical touch remain open.

### Aurora board touch and contrast (2026-12-23)

Expanded the existing sprint Chromium case with an emulated touch context sharing the authenticated cookie. It persisted a status-selector move, reloaded, tapped the card to open its drawer, checked the backend status, and ran scoped axe on the board. The full sprint test passed in 41.5 seconds. Its case ceiling is 90 seconds for the added browser context; suite retries and assertions are unchanged. Manual touch-mode capture found light high-priority pill contrast of 4.44:1 (`#96611a` on `#f2ece4`). The light warning token is now `#895514`, calculated above 5:1 on the mixed pill background. The final 390px capture passed scoped axe and horizontal-width checks. The production frontend build passed. No backend change or rate-limit relaxation was needed. Physical devices remain untested.

### Aurora repository deep-link recovery (2026-12-23)

The repository browser now provides a return path from selected deep links and a recoverable, generic error for stale or unavailable connections. Clearing the selection preserves other query parameters and restores focus to the directory label. The existing synthetic repository Chromium workflow passed with valid-link and post-disconnect assertions, retaining indexing, citations, project association, issue-reference, and cleanup checks. A real rendered 390px dark unavailable state passed scoped axe and horizontal-width checks. The frontend production build and all 11 unit tests passed. No backend routes or permissions changed. Hosted exact-SHA checks still need to run for this checkpoint.

### Aurora dashboard direct actions (2026-12-23)

The overview's New project action now deep-links into the existing role-gated project form. Viewers retain the project-list action. The form's URL state supports browser navigation and focuses the first field. The assigned metric links to the existing scoped My Work view. No backend or authentication rules changed. A native Chromium journey traversed both shortcuts, opened and closed the project form, checked 390px width and mobile form axe, and continued through the established command-palette and workspace-switching assertions. Desktop and mobile screenshots were reviewed. The frontend unit suite passed all 11 cases after the review-detail test waited for both asynchronous query renders within a five-second bound. The test's retry outcome and version/consent assertions are unchanged.

The first shell checkpoint's push run `51293755159` passed. Its PR run `51293765448` failed one of 15 browser cases: axe caught a 4.41:1 intermediate active-link contrast ratio during dark-theme switching in the workspace journey. The shared navigation link now changes foreground and background together while retaining press motion. The unchanged affected native Chromium workspace journey passed in 1.4 minutes, including the dark-theme axe check. Exact-SHA hosted checks must verify the correction.

### Aurora navigation foundation (2026-12-23)

Started from clean pushed `89d3e58`. Refined shared navigation grouping, type, compact accessible names, focus and active states, semantic tokens, and dashboard secondary-action theme contrast. No API or permission predicates changed. The frontend production build passed. Rendered Chromium overview checks covered both themes at 390, 768, and 1440px with no page overflow or scoped axe violations. One parallel unit run timed out while loading review details. An isolated rerun passed all 11 tests. The existing command-palette Chromium workflow passed with an added compact-link assertion. Final screenshots were inspected after using the actual theme control. Native SQLite and deterministic fixtures were used; hosted integration must verify the pushed SHA.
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

### DevCollab Liquid foundations and shell (2026-12-11)
- User's new32-section LIQUID_GLASS_BRIEF.md makes visual/frontend quality the immediate priority while preserving original product/security requirements. Actual baseline audit captured28 sanitized images across public/protected routes and themes; Apple references all blocked by managed403, no bypass/claimed reading. GitHub maps checked e73405d author/committer to sweetsantu05; feature branch/draft PR remain outside main, no history rewrite.
- Implemented original mark/favicon, bundled OFL Geist/JetBrains Mono, semantic light/dark/material/motion tokens, native readable overlays, preference persistence/bootstrap, reduced transparency/motion, grouped floating shell, true compact preference, mobile focus-managed drawer/safe-area dock, real notifications/filter/read controls and profile menu. No backend/auth contract changes or mocked product data.
- Browser review corrected badge contrast, board heading/nested channel landmark, closed-drawer duplicate selectors and mobile toolbar crowding. Streaming buttons now remain above bounded output in a sticky toolbar; duplicate test passages were made unique so retrieval deduplication cannot collapse the cancellation window. Header authentication failures now show session-ended feedback; revocation E2E proves API401 plus an authorized terminal UI state instead of requiring a timing race.
- Final local verification:91 backend tests(53.65s), ten frontend tests and TS/Vite build pass. All14 Docker workflows pass(51.1s), including three reviewed real component snapshot comparisons; separate snapshot comparison and all three streaming cases pass.34 final route/theme/width captures have zero axe findings/overflow/page errors. Six real shell interaction states are retained. No full WCAG/all-screen/manual-device claim.
- Measured local initial-load diagnostics: overview LCP444ms/CLS0.02336; projects536ms/0.02334, single samples,1440x900, Linux headless Chromium156, localhost/shared Cloud/no throttling. No Lighthouse/INP/field/60fps result claimed. Current gzip sizes reported by Vite: main116.06kB, deferred knowledge54.52kB, CSS9.32kB.
- Next original landing/authentication, then onboarding/dashboard/dedicated workspaces. The new UI_UX_PROGRESS.md records evidence and continuation; full redesign/final report remain unfinished. Push this coherent foundation checkpoint and verify remote CI.

### DevCollab Liquid public product and secure forms (2026-12-11)
- Foundation4ba45de verified green in Actions48763560115. Built original landing with genuine synthetic interface captures, preview dialog, source/learning links; redesigned login/signup/verify/forgot/reset while preserving session, consent and recovery contracts. Password visibility, guidance, themes and mobile forms are real controls.
- Fixed generated public asset permissions for unprivileged Nginx (previous bootstrap/favicon/showcase403), externalized CSP-blocked tiny font, and aligned accessible labels. No secret/source-directory permission changes or CSP weakening.
- Deferred private route modules, kept shell mounted across route suspension, rendered public root independently of cookie refresh, and preloaded only the root theme-specific hero. A gated real-refresh browser test proves the public page can render during session recovery without changing protected authorization.
- Final ten frontend tests/build pass; all15 rebuilt Docker workflows pass(1.2m), including three reviewed pinned component snapshots.38 final public captures show zero detected axe/overflow/broken images/resource failures. Desktop light landing/mobile dark registration manually reviewed. Existing91-backend evidence is from unchanged foundation source; no new backend result claimed.
- Lighthouse13.8 mobile simulation: performance97/accessibility100/best practices96; FCP1058ms,LCP2664ms,CLS0.01458,TBT36ms; previous local sample88/100/92 retained. Local shared Cloud/single samples, not field/INP/controlled capacity evidence. Expected anonymous refresh401 remains.
- Next guided onboarding/actual-data dashboard, then dedicated product routes and comprehensive visual acceptance. Full redesign remains incomplete; verify this checkpoint remote CI after push.

### Guided onboarding and workspace dashboard (2026-12-16)
- Added optional user/workspace-scoped first-run guide using existing project, issue, invitation, GitHub fixture and AI capability APIs. Users can skip and resume; actual project/issue/repository data informs progress. The fixture repository is explicitly identified as synthetic.
- Replaced the basic overview with actual dashboard API data, including aggregate metrics, project completion, assigned issues, activity, active sprint progress, deadlines, AI reviews, repositories, and unread notifications. Added backend dashboard fields and cache regression coverage for assigned issues, project progress, and active sprints.
- Browser verification passed the complete guided setup and existing project board/AI review persistence flow in Docker Chromium (1 workflow,24.7s). Frontend unit tests (10), build, Ruff/mypy, and focused backend cache tests (2) pass. Full backend run had90 passes and one stale cache-count expectation; that assertion is corrected, but the full suite has not yet been rerun. Dashboard desktop screenshot reviewed and390px dashboard check had no horizontal overflow.
- Full backend suite passes91 tests after correcting one stale cache-count assertion; the original UI 10 tests/build, Ruff/mypy, focused cache tests, and the guided setup/board/review browser flow all pass. Desktop and390px dashboard captures were reviewed; the mobile page had no horizontal overflow. No main changes. The full visual redesign and broader route/theme/accessibility review remain incomplete; check remote CI after pushing this feature branch.
- First pushed Actions runs passed backend and frontend jobs; integration found a stale “Workspace overview” assertion and an axe finding for an aside nested within the main landmark. Updated the test to assert the personalized heading and changed the dashboard side column to a regular div. Follow-up73dc91e passes Actions49759441166 across backend, frontend and integration, including all15 browser workflows and service/restore checks.

### Project workspace overview and issue drawer (2026-12-16)

- Implemented the first dedicated project-workspace visual slice on `feature/devcollab-initial-platform`, continuing from `599a47f10f7c0253204a7fcc53b6302728dc3b94`. The completed onboarding/dashboard flow remains intact and is not recreated.
- Project overview uses the existing scoped dashboard endpoint for real issue counts, status breakdown, activity and due dates. Archived projects avoid misleading zero-value metrics. Project search now checks name/key/description; status and grid/list controls are available.
- Project views are addressable as Overview, Board, Issues, Backlog and Sprints. Issue filters include status, sprint, priority, type, assignee, label and supported server sort modes. Issue detail is a native modal drawer with direct URL state, real update/comment/activity/archive operations, viewer and archived read-only handling, Escape close and focus return.
- Visual evidence: `docs/assets/liquid/projects/project-overview-light-1440.png` and `docs/assets/liquid/projects/issue-drawer-light-1440.png`; both are synthetic browser-fixture data. Inspected captures. The browser journey checks 390px page width and axe on overview and drawer.
- Validation: frontend 5 test files/10 tests passed; production build passed; Docker Chromium guided setup/project/issue journey passed (1); sprint create/assignment/progress/completion journey passed (1); collaboration private-access/reconnect journey passed (1). Collaboration timeout investigation located a cold public-channel reconnect exceeding the previous default 5-second assertion wait. That assertion now allows 15 seconds without changing expected state/assertions or retries; per-test ceiling is90 seconds. Focused run passed in55.9s. Main untouched.
- Next: project issue edge cases and advanced filtering, then Kanban interaction/visual redesign and sprint planning UX. Do not claim overall redesign completion.

### Kanban and sprint planning (2026-12-16)

- Redesigned Kanban columns and cards, added drop target feedback, collapsible columns and lane-scoped quick create; existing keyboard status/reorder actions, persistent backend ordering, optimistic rollback and error feedback remain intact. Browser coverage verifies an actual drag from To Do to Backlog and reload persistence.
- Added tenant-authorized `/issues/counts`, applying the same server filters as issue listing and counting all matching non-archived issues by status. Board lanes and issue totals no longer mistake the visible 50-row page for the project total. Added regression coverage for priority/type/label combinations, archiving and unauthorized access.
- Sprint planning lists sprint issues and backlog, supports direct versioned assignment/reassignment, validates end date against start date, preserves progress/estimate totals and explains unfinished issue handling on completion. No backend security or concurrency policy changes.
- Axe identified low contrast in the sticky breadcrumb when glass overlays sprint content. Changed breadcrumb text to the existing main-text token; axe now passes on overview, Kanban light/dark, issue drawer light/dark and sprint planning.
- Reviewed and retained synthetic fixtures in `docs/assets/liquid/projects/`: overview, issue drawer, Kanban light/dark and sprint-card captures. Workspace and sprint routes pass mobile390px overflow checks.
- Validation: backend92 tests; Ruff and mypy22 modules; frontend unit5 files/10 tests; production build; Docker Chromium workspace and sprint workflows pass (2), covering filter totals, drag order persistence, issue drawer keyboard focus, sprint date edge, backlog assignment/progress/complete behavior. The collaboration timeout fix from the previous checkpoint is separately green (55.9s focused run); retries remain zero.
- Next continue issue management edge cases and further sprint/board polish. Overall redesign remains incomplete; main untouched.

### Issue detail authoring and dependency links (2026-12-16)

- Added safe Markdown rendering for issue descriptions and a Write/Preview authoring mode that preserves text while switching. Raw HTML and images do not render; external Markdown links use `noopener`/`noreferrer`.
- Added real project-scoped issue dependency navigation, add and remove controls on top of existing endpoints. Existing server checks still enforce project membership, duplicate prevention, cycle rejection and write permissions. Candidate reads use the endpoint's 100-item maximum.
- Improved focus restoration after a save replaces the original board card. Issue-local forms are keyed to clear stale errors/success states when switching between issues in the drawer.
- The Docker Chromium workflow saves Markdown, checks safe preview, creates/removes a dependency, verifies cycle rejection and stale error cleanup, and retains keyboard Escape/focus restoration plus axe checks. Axe and no-overflow checks also pass with the drawer open at 390px. Frontend 5-file/10-test suite and production build pass. Reviewed screenshots: `docs/assets/liquid/projects/issue-dependencies-dark-1440.png` and `issue-dependencies-dark-mobile-390.png`.
- Remaining work includes deeper issue/filter edge cases, sprint lifecycle details and broad route/theme/viewport acceptance. The redesign is unfinished; `main` remains unchanged.

### AI assistant workspace (2026-12-16)

- Reorganized the existing assistant into a responsive conversation workspace with a private history sidebar, local search over the API's recent history, saved-generation recovery, clearer source-backed conversation cards and an explicit demo-provider label. Added suggested prompts and an auto-growing composer with Enter-to-send and Shift+Enter newline behavior.
- Kept the assistant request API unchanged: workspace-wide keyword/vector retrieval, explicit external-processing consent, durable request identities, stream cancellation, retry, recovery, and erasure all retain the existing contracts. Project/repository selectors remain out of the UI because the current assistant endpoint does not accept scoped project/repository context.
- Visual review found and removed a sticky-composer overlap with answer text. Responsive layout was reviewed at1440px and390px; axe checks pass at mobile width in both light and dark themes, with no horizontal overflow. Screenshots: `docs/assets/liquid/assistant/assistant-desktop-1440.png`, `assistant-mobile-390.png`, and `assistant-dark-mobile-390.png`.
- Validation: frontend 5 test files/10 tests and production build pass. Docker Chromium knowledge workflow passes with suggested prompts, local history search, mobile axe/overflow and conversation persistence. All three assistant streaming workflows pass, including Enter/Shift+Enter, cancellation/recovery, lost-completion idempotency and request-data erasure (4 browser workflows total).
- Actions for preceding `8c907e2` reported backend/frontend success but integration browser-step failure; GitHub's workflow log endpoint returned managed403, so the failing browser case is not identifiable from current metadata. The focused local project workflow passes and collaboration assertions/security were not weakened. Check Actions on this next push.
- Remaining brief work includes assistant code-block UX, project/repository-scoped context only if supported by a deliberate backend contract, AI review/repository/knowledge/collaboration route polish, and broad theme/viewport acceptance. No overall redesign completion claim; `main` remains unchanged.

### Assistant fenced code blocks (2026-12-16)

- Added safe fenced-code presentation to shared assistant/knowledge Markdown: language labels, copy-to-clipboard with success/failure status, and expand/collapse for long blocks. The renderer remains escaped and text-only.
- Added unit and real-browser coverage. Frontend tests pass (5 files/11 tests), TypeScript/Vite production build passes, and Docker Chromium knowledge workflow passes after creating/editing a backend-backed document and verifying clipboard contents. Reviewed `docs/assets/liquid/assistant/assistant-codeblock-1440.png`.
- Actions for parent `69fc9b2` have backend/frontend checks passing and integration failing, with no failed test name in available check metadata. Managed log access was denied; no assertions or security checks were weakened. Recheck this milestone's run and diagnose through accessible evidence.
- Remaining work: AI review/repository/knowledge/collaboration route polish and complete theme/viewport/accessibility acceptance. Redesign remains incomplete; `main` remains unchanged.

### AI code review workspace (2026-12-16)

- Replaced the all-jobs vertical review page with a real-data workspace: a source/context composer and consent, provider status, selectable recent review history and a focused result pane. New jobs select their returned ID. Changing selection replaces the URL query, preserving standard browser Back navigation.
- Existing review behavior remains: durable submission key handling, asynchronous status refresh, consent on retries, cancellation, versioned resolve/reopen/dismiss actions, severity filter and remediation clipboard copy. Demo-provider disclosure and the “source is never executed” notice remain prominent. No backend or security controls changed.
- Local frontend suite (5 files/11 tests) and production build pass. Docker Chromium workspace flow passes against the synthetic demo reviewer; finding resolution, history selection, light desktop axe, dark mobile axe and 390px overflow are covered. Screenshots reviewed at `docs/assets/liquid/reviews/review-workspace-light-1440.png` and `review-workspace-dark-mobile-390.png`.
- The pushed parent `0c60dc5` has backend/frontend checks passing and the integration browser-regression step failing. Available GitHub job metadata names the step but not the test; managed log access denied the failure log. Local workspace passes, and the focused collaboration reconnect/access flow just passed in18.6s with retries still zero. Do not relax assertions, retries or security; remote failure attribution remains unresolved.
- Remaining visual work includes repository intelligence, knowledge and collaboration route polish, then full light/dark/reduced-motion/reduced-transparency/viewport review. The complete redesign is still pending; `main` is untouched.

### Repository intelligence workspace (2026-12-16)

- Reframed `GitHubPanel` as a real source workspace with a connection surface, connected repository snapshot cards, and a distinct workspace code/knowledge search pane. Preserved real branch/commit/PR/diff details, sync, snapshot indexing, vector generation and search citations.
- Kept explicit external embedding consent and current capability gating. No fabricated GitHub feature, index progress or new backend contract was added; current bounded snapshot indexing remains a separate backend backlog item.
- Validation: frontend 5 files/11 tests and production build pass. Docker Chromium repository journey passes (5.6s): connect the labeled fixture, index, search and inspect README citation, confirm assistant retrieval, disconnect, and verify citation removal. Axe passes at light desktop and dark mobile; page has no horizontal overflow at390px. Reviewed `docs/assets/liquid/repositories/repository-workspace-light-1440.png` and `repository-workspace-dark-mobile-390.png`.
- Remaining: focused repository file navigation/syntax display polish, knowledge and collaboration routes, notification/settings surfaces and complete theme/viewport acceptance. `main` remains unchanged.

### Collaboration workspace (2026-12-16)

- Refined the channel sidebar, thread status/history/composer and inbox/activity surfaces while preserving workspace-channel permission data, private access grants, live socket messaging, mentions, edit/delete, reconnect catch-up, explicit read cursors and notification preferences. Mobile bottom navigation is accounted for; the composer’s bounds are verified above it without overlaying or removing message controls.
- Validation: frontend unit suite (5 files/11 tests) and production build pass. Docker Chromium private/public collaboration workflow passes (21.4s) with two browsers, synthetic invite verification, unread/read persistence, offline WebSocket catch-up, private channel denial/grant/revoke, and session logout. Axe passes on desktop light/mobile dark; mobile page width is390px and composer clears the dock. Screenshots are in `docs/assets/liquid/collaboration/`.
- Remote Actions for `6f5e085` show backend/frontend success and integration browser regression failure. Test-level failure logs remain inaccessible. Focused local collaboration has passed three recent runs (18.6–22.6s); the 15-second reconnect-state wait, 90-second ceiling and `retries=0` are unchanged. Root cause for the remote-only failure remains undetermined.
- Remaining: knowledge/editor and notification/settings polish, route-wide reduced-motion/transparency/themes/width checks and final performance/visual acceptance. `main` remains unchanged.

### Knowledge workspace (2026-12-16)

- Reworked the real knowledge documents route into a searchable library and responsive editing workspace. Search matches title, author and tags; document selection is reflected in the URL. The document editor and safely rendered Markdown preview sit side by side on desktop and stack on narrow screens.
- Existing backend document CRUD, project association, revisions, retrieval and safe Markdown behavior remain intact. Revision history stays immutable and excluded from active retrieval.
- Verification: frontend unit suite (5 files/11 tests), production build and focused Docker Chromium knowledge journey (1) pass. The browser journey checks empty search results, document creation/save, project association, historical version content, safe code blocks and private assistant retrieval. Desktop light and mobile dark axe checks report zero findings; 390px has no horizontal overflow. Reviewed captures are in `docs/assets/liquid/knowledge/`.
- Two remote `97c5c5a` workflow attempts are recorded: the first had a backend pytest failure and skipped integration; the follow-up passed backend and frontend but failed the integration “Browser regression with synthetic mail and embeddings” step. The available job metadata does not identify the test or failure detail, and managed log access is denied. The focused knowledge workflow passes locally. The remote browser failure cause remains unknown.
- Next: notification/settings polish and broad route/theme/viewport/accessibility/performance review. Full redesign remains unfinished; preserve `main`.

### Notification center and workspace preferences (2026-12-16)

- Added an API-backed workspace notification toggle to the global center with immediate state feedback, rollback on request failure, and preference persistence across reload. The center also labels actual event kinds and retains read/unread filters, individual/bulk read actions, and the latest-page empty state.
- Added channel navigation for existing message notifications. `GET /notifications` returns the channel ID only for `message.*` event records visible through the existing current-permission predicate. The private-channel test checks a granted member receives the ID and that the notice disappears after revocation. No broader event coverage was invented.
- Fixed axe findings in the new populated center (status marker semantics and light-mode event label contrast) and command palette category text contrast. No accessibility assertion was weakened.
- Validation: backend Ruff plus collaboration/private-channel tests (14 passed); frontend unit suite (5 files/11 tests) and build; Docker Chromium command/search settings flow and two-browser collaboration/private access flow (2 passed). Axe passes for notification center desktop, populated light theme and mobile dark theme; no page horizontal overflow at390px. Screenshots are under `docs/assets/liquid/notifications/`.
- Next: broad route-level viewport/theme/accessibility/performance acceptance and continue remaining feature backlog. Preserve `main`.

### Account and workspace settings (2026-12-16)

- Polished profile/security settings while retaining current account APIs and flows. Added active workspace name and role, with owner/admin rename gated in the UI and sent through the existing authorized workspace endpoint. Workspace creation and invitation flows remain intact.
- Focused Docker Chromium account and workspace journeys pass; workspace journey includes onboarding, project, issue/review, accessibility, and mobile overflow coverage. Frontend tests/build pass. Fixed the review status badge contrast discovered by axe without changing assertions.
- Captures: `assets/liquid/settings/`. Remaining visual transformation and full acceptance are still in progress.

### Cross-route acceptance fixes (2026-12-16)

Collaboration read-action disabled styling now preserves dark-mode text contrast; its two-browser workflow passes. The pagination E2E now navigates to the Issues tab and asserts the real total count plus 50/4 rows across pages, preserving its filtering and boundary checks. Focused browser flows pass; frontend 11 unit tests and production build pass. A broader run passed 13/15; the two later tests encountered the documented registration cap after earlier local runs. A clean isolated stack attempt was blocked by Docker filesystem exhaustion. Assertions/security controls and registration limits were not weakened.

### Release integration diagnosis and theme correction

- The integration job for `776d2af` failed in the landing-page axe check. GitHub check annotations identify the two mismatched button foreground/background pairs during a theme change. Applying shared button backgrounds immediately keeps contrast aligned with the text while preserving the border, shadow and press transitions.
- The landing test retains its accessibility, focus and signup checks and now exercises both themes at all requested widths. The review workflow reports synthetic account and workspace creation status before opening the review UI.
- Baseline Docker Chromium run on the existing healthy stack after the registration window cleared passed 15/15 in 1.4 minutes. The rebuilt landing workflow passed in 5.8 seconds. Backend 92 pytest cases, Ruff, mypy and frontend 11 unit tests and production build passed.

### Dedicated My Work

Added a workspace-scoped assignment query with bounded paging. It returns the current user's assignments ordered by due date, with explicit open, completed and cancelled views in the UI. The browser journey covers 25/1 rows over two pages, reload, issue drawer navigation and Back, status reset, and desktop-light and 320 px dark axe checks. The API test covers isolation, archived issues and projects, due date ordering, completed filtering and nonmember denial. All fixtures are synthetic.

The full test rerun on the deployed theme-fix source `f3defe5` passed all 15 browser workflows in 1.6 minutes using two Chromium workers and the existing PostgreSQL, Redis, RabbitMQ, deterministic embeddings and synthetic mail stack. The My Work tree separately passed all 93 backend tests, Ruff, mypy, all 11 frontend tests and the production build. The PowerShell guide now covers fast-forward updates, module launches, dependency locks and port selection. Windows commands were reviewed in Linux and were not executed on Windows.

### Review notification outcomes

Review completion and failure notices open the corresponding review. The inbox resolves IDs in one bounded query and checks the recipient, workspace and review existence before returning a destination. Existing message visibility checks still govern private-channel notices. A broker rejection or invalid execution mode now records a failure outcome only if the queued version still matches. Recovery exhaustion records the outcome in the same transaction as its fenced update. Existing per-review, per-outcome deduplication and workspace preferences apply.

Focused Intel, collaboration and private-channel regressions passed (18 tests). Chromium on the migrated SQLite test stack verified a completed demo review and notification deep link, with axe on the notification panel. The API test verifies duplicate submission produces one notice, another workspace has none, and a deleted review has no destination. Frontend 11 unit tests and production build passed.

The review notification checkpoint also passed the full 93-test backend suite, Ruff and mypy. Added a release checklist documenting the current evidence and remaining gates.

### Keep opening surfaces readable

The push check for `5432543` passed backend, frontend, service workflows and backup restore. Its browser suite passed 14/15. The collaboration case failed the notification axe assertion before its reconnect steps, with 4.28:1 helper-text contrast in the opening panel. The PR run for the same source passed all jobs, consistent with the failure depending on animation timing.

The shared entrance animation now keeps dialogs and popovers fully opaque while retaining movement. A local comparison of the previous and corrected keyframes measured opening opacity 0 and 1 respectively. The existing two-browser test now asserts full opacity on the notification panel's opening event and retains the original axe, reconnect and authorization assertions. The corrected production frontend passed the collaboration and landing workflows (2/2) against the existing Compose services. Frontend 11 unit tests and production build passed.

### Work, sprint, repository and invitation notifications

Issue assignment and removal, explicit mentions, relevant comments and subscribed status changes now create event-specific notices in the issue transaction. Recipient calculation deduplicates overlapping roles, filters to current members, excludes the actor, and honors the existing workspace preference. Sprint transitions notify the project owner and sprint participants. Repository synchronization updates notify workspace managers when repository state changes, and signed webhook changes alert managers when a sync first becomes necessary. The inbox resolves issue, sprint and repository destinations in batches and drops the link when the target is unavailable. Private channel predicates remain authoritative.

Verified users can open pending workspace invitations in the notification center even before joining a workspace. The durable invitation is the source of truth and is separate from workspace unread/read counts. Inviting an address again with the same role reuses its pending invitation. The existing 30-second polling and collaboration invalidation are supplemented by a refresh on opening the panel. Older notifications use a server cursor. Dedicated push delivery for all event kinds and an invitation read ledger remain open.

Local verification: 95 passed in the full backend run, then all three notification-specific cases passed after adding the sprint/repository regression. Ruff, mypy, 11 frontend tests and production build passed. Native SQLite Chromium passed the two-user invitation/assignment/subscription, collaboration reconnect and private access workflow in 28.5 seconds. Sprint and repository browser journeys also passed on the native fixture stack.

### Durable repository indexing

The repository UI now submits an idempotent indexing job and shows queued, running, completed, failed and cancelled states, actual eligible files examined, cancellation and fresh retry. PostgreSQL enforces one active job per connection. Celery claims each attempt atomically and beat redelivers queued work after a broker outage or recovers an expired worker claim. Publication checks current connection and requester role and fences by the active attempt. Cancellation, disconnect and permissions changed during a fetch cannot publish. The old snapshot remains available until the replacement and stale vector cleanup commit together. A repeat of the same branch/commit and index format keeps the existing embeddings. Changed snapshots remain bounded whole replacements.

Local 101 backend tests, Ruff, mypy, 11 frontend tests and production build passed. Native Chromium repository, review and two-browser collaboration paths passed. An isolated database and dedicated RabbitMQ queue on the Docker services verified actual PostgreSQL/Celery publication after terminating a worker that held the claim, with the old snapshot still available until recovery. The normal CI worker smoke also submits and polls a fixture indexing job using the same synthetic account as the review smoke.

### Analytics, report exports and CI regression repairs

Added UTC date-filtered engineering analytics, current project/issue status and workload, completion trend and lead time, sprint estimates, review finding breakdown and workspace assistant/repository activity. Added owner/admin CSV and JSON exports with a 500-row bound, rate limiting, tenant authorization and CSV formula escaping. Verified daily grouping, lead-time arithmetic and CSV against PostgreSQL in an isolated database.

Fixed a knowledge editor race reported in the notification CI runs. The editor now waits for the authoritative document detail instead of staging selection from both the list and detail query. The browser test holds the detail response until it observes the loading state, then verifies the edited immutable revision. Fixed the CI sprint test race by waiting for the successful completion PATCH before reading unfinished issue state. Existing postconditions still apply.

Verification: full backend 103 tests, Ruff and mypy; 11 frontend unit tests and production build. After the immediate-completion timestamp fix, seven focused analytics/work tests passed. The Chromium portfolio fixture passed project-filtered analytics, the CSV download with a neutralized formula, and the axe/viewport checks at desktop light and 320 px dark. The knowledge and sprint browser reproductions passed. The isolated Docker PostgreSQL fixture confirmed the new analytics query and CSV path.

### Workspace audit and job diagnostics

Owners and admins can inspect the paginated workspace event log and scoped job counts. Administrative membership and invitation changes now leave transactional entries. The administrative entries are excluded from the general activity feed. All audit queries preserve private-channel grants, including for owners and admins. The feature displays persisted event summaries and coarse counts, without provider credentials or infrastructure addresses.

Full backend run: 104 passed. Ruff, mypy, 11 frontend unit tests and production build passed. The browser journey verified the audit page, event filter and axe. Negative API tests verify role downgrade, cross-role access and private-channel confidentiality.

### Reproducible synthetic demo

Added a loopback-only development seed that uses the actual authentication, verified invitations, issue/sprint, knowledge, repository job, AI review and collaboration APIs. The same namespace reuses its existing fixture and deterministic job/message keys. Ran it twice with generated private credentials on the migrated local test stack and confirmed one workspace, project, document, review and message; two members; four issues; a searchable two-chunk fixture and a recorded completed issue. Updated the demo walkthrough and the learning handbook with current release flows and interview prompts.

### Recovery verification, demo captures and scheduled retention

The interrupted isolated pgvector browser pass was recovered from the persisted test result. A follow-up PostgreSQL service check used a disposable database and confirmed deterministic 64-dimensional retrieval and citations, model and tenant separation, a fenced replacement job, stale-vector removal before re-embedding, retrieval from the replacement branch, and cleanup on disconnect. Vector citations now include repository and branch alongside commit and line range. The indexed fixture is synthetic and the embedding provider is deterministic.

Ran the portfolio seed twice, then signed in through Chromium and verified the synthetic dashboard and recorded analytics. Reviewed desktop light and 390 px dark captures. Both scoped analytics axe runs passed and the 390 px check found no horizontal page overflow.

Added the bounded Celery beat retention sweep for expired challenges, invitations, unconfirmed previews, old rate buckets and sessions beyond their replay grace period. Assistant content redaction is explicit opt-in and preserves the durable request key and active work. Focused retention, identity and tool tests passed (13). The isolated PostgreSQL sweep removed the expired challenge, retained the unexpired record and did no additional work on repeat.

### Transactional engineering history

Added original issue status, reopen and completion facts, with cycle time starting at the first recorded in-progress transition in each cycle. Existing set-of-currently-done counts remain unchanged. Sprint closure records linked issue/point totals before backlog return, and actual review finding changes are captured with optimistic concurrency in the same transaction. There is no synthetic backfill. PostgreSQL verification in a disposable database passed migration, UTC grouping, reopening with two separate completions, and sprint completion snapshots. Retention and vector replacement also passed in that database.

History verification also passed five focused lifecycle/migration tests, frontend unit tests and build, and the existing Chromium pagination/analytics/export/audit and sprint journeys. The analytics flow verifies that creating a done issue appears in recorded completions with no invented cycle-time sample.

### Issue hierarchy and project knowledge

Added parent selection, subtask creation, linked-issue navigation and bounded browsing to the existing issue drawer. Version and same-project checks remain enforced by the server. The hierarchy endpoint hides archived destinations and ancestry traversal is bounded. Project knowledge links to a server-filtered document library and starts new documents with the project selected. The editor now preserves that selection when project options arrive asynchronously.

The recovered browser run initially exposed a cleared project association and a screenshot timeout near the end of the broader workspace test. The fix keeps the project association controlled. The hierarchy checks now run in the shorter pagination workflow, leaving the original workspace journey intact. The resumed knowledge and pagination browser workflows both passed. CI now publishes backend coverage from its existing locked pytest-cov dependency.

### Issue repository references

Issue editors can attach and remove commits and pull requests from connected repository snapshots. The API checks the project, issue, repository workspace and selected snapshot reference before creating the association. Duplicate attachments return the existing record. The project overview lists repositories linked from active issues. Disconnecting a repository removes its links. Synthetic references open the repository inspector, and live references use server-built GitHub destinations.

API checks cover commits, pull requests, duplicate attachment, invalid references, cross-workspace and cross-project requests, viewer permissions, removal and disconnect cleanup. The browser regression uses the existing synthetic repository. Provider-wide pagination, rate-limit backoff and direct project associations independent of issues remain open.

A disposable PostgreSQL database passed migration upgrade, downgrade and a second upgrade. Schema inspection confirmed both cascading foreign keys and uniqueness across issue, repository, kind and reference. The first broad browser run caught a duplicate hierarchy landmark when switching issues. Distinct React keys reset each panel correctly when the active issue changes.

### Bounded GitHub reads

GitHub metadata synchronization now reads up to three pages each for branches, commits and pull requests. Pull request details read up to three pages of changed files. Requests construct pages on the fixed GitHub API host, share a read deadline and retry a transient network or upstream failure once. Throttled responses return `Retry-After`, and a failed sync preserves the previous snapshot and its timestamp. Public connections make unauthenticated reads. Configured reads require the token and repository allowlist on every request. The repository page displays the last synchronization time, pending updates and preview limits.

Transport-fixture tests verify the second page, the page cap, the fixed host, credential scope, a transient retry, a throttled sync preserving its snapshot, and local revocation of configured reads. Unauthenticated live checks read this repository and retrieved 60 commits and 60 pull requests from `pytest-dev/pytest`. Live private repository behavior requires an authorized integration.

### Browser and rate-limit regression stability

Saving a knowledge revision keeps the document open and updates the editor from the server response. The browser regression checks the active document URL and both stored revisions. Creation keeps the existing loading gate for the first detail read. The repository journey inspects the linked reference with axe and captures the rendered panel. The guided setup and workspace test has 90 seconds for its existing assertions and visual captures, after the trace showed the 60-second budget expiring during the final workspace settings checks.

The login throttle test controls the fixed-window clock. It verifies 20 failed logins, the 21st response and `Retry-After`, then the first failed login in the new window. The application throttle is exercised directly with its existing limit and database counter.

The full native Chromium run passed 14 workflows, including collaboration reconnect and access revocation. The pgvector-only case is skipped in SQLite. The production frontend build and 11 frontend unit tests also passed. Reviewed the issue drawer on mobile and the linked pull request panel on desktop.

### Private-channel manager recovery

Migration 180 adds a unique management designation on an existing private grant and backfills eligible original creators. Grant mutations and management transfers serialize on the channel lock. Transfer and recovery preserve the existing read grants. Workspace removal cascades the grant and a viewer downgrade clears the management designation. Current-grant filtering applies to the new channel audit events.

The 16 focused API and migration tests, Ruff, mypy, Vite build and 11 frontend tests passed. The isolated PostgreSQL check produced one successful recovery and one conflict under concurrent requests. The same fixture verified duplicate grants, grant revocation against a blocked message writer, workspace removal against a blocked writer, and concurrent read acknowledgements. The native two-user Chromium journey passed with manager transfer in both directions, existing WebSocket revocation checks and scoped axe scans.

### Direct project repositories

Migration 190 adds direct project associations with cascading foreign keys and uniqueness per project and repository. The project accepts existing workspace connections only, preserves read access on archived projects, and keeps issue references independent. The project overview distinguishes references inherited from issues and lets editors associate repositories from a paged workspace list. Project knowledge keeps its existing project filter. Assistant retrieval is still workspace-scoped and does not imply a project filter from the association.

Six focused repository and migration tests, the Vite build and 11 frontend tests passed. The native Chromium workflow attached a repository before any issue reference existed, removed the project association while retaining the issue reference, reattached it, and verified disconnect cleanup. The 390 px project repository panel passed scoped axe and horizontal-width checks. The screenshot was reviewed with synthetic data.

### Readiness and release rehearsal

Readiness checks the Alembic revision and a core table. The API returns a sanitized 503 for timed-out pool checkout. The disposable PostgreSQL rehearsal passed for blank and stale schemas, a deliberately failed migration followed by restart readiness, single-connection pool saturation, and database connection refusal and recovery. Liveness stayed available. CI now runs this rehearsal alongside the existing service checks.

Two demo seed runs preserved one workspace, two members, one project, four issues, two sprints, one repository, one document, one review and one message. The local 120-issue pagination and analytics timing samples are recorded in the release acceptance notes. The Windows guide describes native module commands, and the eight-minute demo guide and release engineering case studies use the current workflows.

### Premium frontend baseline, shell loading and tablet dashboard

Audited six public routes and seventeen authenticated views with a synthetic backend. Added the static workspace loading state, focusable skip-link landmarks, and a tablet KPI layout that keeps setup status labels intact. Moved settings code behind a route boundary, retaining the existing request and cache rules. The [premium frontend audit](PREMIUM_FRONTEND_AUDIT.md) records the 390 to 1440 pixel screenshot comparisons, nine width checks, scoped axe scans, build sizes and alternating production-preview timings.

### Premium frontend browser follow-up

The expanded viewport sweep passed 414 checks across 23 views, two themes and nine widths. A loaded browser run checked the retried assistant conversation while it was still receiving data. The regression now checks the retry stream's HTTP response and waits for the terminal conversation UI within the existing test budget. The three focused streaming workflows passed, covering cancellation and retry, lost completion recovery, and erasure.

### Phase 3 repository connection

The Phase 3 audit and OAuth checkpoints passed exact-SHA hosted checks. Encrypted, expiring and revocable per-repository credentials are committed and pushed separately. The next checkpoint adds manager-scoped, bounded GitHub discovery with no token retention before connection, server-side selected-repository revalidation, credential status and management controls, identity status, metadata and responsive layouts. Existing public, configured and synthetic paths and project association remain available. See [access policy and limitations](integrations/REPOSITORY_CONNECTION.md). Live private-provider acceptance has not run.

### Phase 3 incremental indexing

Repository connection `81d5d80` passed both hosted runs, including the Docker integration job. The next change adds a bounded Git blob manifest to the connection snapshot, skips unchanged downloads, moves unchanged chunk IDs on renames, retains matching chunks inside changed files, removes deleted and replaced source rows transactionally, and generates only missing vectors for the active provider/model. Fenced durable job and direct index publication share the new path; older format and branch changes fall back to a bounded full rebuild. [Design and limits](integrations/INCREMENTAL_INDEXING.md). Synthetic delta tests verify vector identity and rollback without an external provider. The full backend suite passed 164 tests at 90% coverage before the final chunk-retention refinement; focused follow-up, Ruff and mypy passed. Exact-SHA hosted checks and live provider acceptance are pending.

### Phase 3 durable webhooks

Incremental indexing `d2453da` passed both hosted runs, including Docker integration. The signed receiver now commits bounded event metadata before background dispatch. A fenced worker and beat reconciler process push, pull request and repository change signals without using payload content as source data. Current connection authorization is rechecked; delayed events after a successful sync are ignored. Owners/admins can inspect sanitized delivery diagnostics. Migration 220 marks old delivery rows succeeded. The exact-body HMAC and duplicate constraints remain in force. Full local backend passed 167 tests at 91% coverage; focused signing/worker tests, Ruff, mypy and disposable SQLite migration round trip pass. [Processing contract](integrations/WEBHOOK_PROCESSING.md). Live GitHub delivery and the exact-SHA hosted webhook checks remain pending.

### Phase 4 developer experience audit

Branch `feature/developer-experience` starts at verified Phase 3 webhook head `f99e0f6`; push and PR runs 52138716513/52138720859 passed. Phase 3 PR #4 remains draft and unmerged, with later integration and live acceptance work open. Source audit found no non-mutating preflight or launcher-owned process lifecycle, a native relative SQLite URL and ephemeral default JWT key, manual migrations, stale Docker-first Windows branch instructions and no Windows runner evidence. The [DX audit](deployment/DEVELOPER_EXPERIENCE_AUDIT.md) lists the mode contracts and ordered work. No runtime behavior changed in this documentation checkpoint.

### Phase 4 environment doctor

Added a standard-library native/Compose preflight with human and JSON reports and a thin PowerShell 5.1 wrapper. It checks executable and runtime availability, lockfiles and installed dependencies, disk, native JWT presence, SQLite/PostgreSQL migration state, ports, Docker engine/Compose/WSL and optional AI capabilities. Read-only SQLite and sanitized subprocess probes do not emit credentials. Five isolated tests cover revision checks without database writes, occupied/invalid ports, secret redaction, source-head parsing and missing tools. Both modes were executed on Linux Cloud; no Windows execution claim. The audit checkpoint `c38aaa4` passed hosted push and PR runs. Doctor checkpoint `b7b2dd9` is pushed.

### Phase 4 configuration profiles

Added a separate native development example with SQLite, demo AI, disabled embeddings and local jobs. The existing exclusive-create initializer now accepts `--mode native` for an ignored `.env.native` and preserves the default Compose `.env` behavior. Compose explicitly passes `APP_ENV`, and [profile documentation](deployment/CONFIGURATION_PROFILES.md) explains process precedence, optional integration credentials, background limits and secret handling. An isolated initializer test verifies fresh keys, private file permissions on POSIX and non-overwrite behavior. The shared launcher loads the native profile in the next checkpoint.

### Phase 4 native launcher

Added a Python orchestration entry point and thin PowerShell wrapper. Native startup checks dependencies and ports, generates a private profile once, takes a consistent online SQLite backup before Alembic under an exclusive migration lock, starts module-based Uvicorn and Vite, waits for both HTTP readiness checks, and stops only processes it created on Ctrl+C. Installs require `--install`/`-Install`. Service logs stay in an ignored, rotated directory, with API access logging disabled to avoid sensitive URL capture. Nine focused DX tests passed with Ruff and mypy. A real Linux Cloud smoke against a disposable SQLite database and alternate ports reached both HTTP endpoints and exited cleanly. Windows PowerShell execution remains unverified.

### Phase 4 cross-platform startup

The same Python launcher now handles native and full Compose modes, with a thin POSIX shell wrapper. Docker startup validates the engine, Compose v2 and private settings, starts the existing stack with bounded health waiting, then checks container API readiness and the published frontend. It keeps monitoring optional and leaves named volumes untouched. Mode-specific default ports are unit tested. The native frontend origin was corrected to match the browser's `127.0.0.1` host, preserving auth and CORS behavior. A full Docker launcher smoke passed on Linux Cloud with a temporary CA BuildKit secret overlay: container API readiness, web root and proxied health returned 200. Normal Cloud image build failed TLS validation without the session CA; no application settings or TLS controls were weakened. Services were stopped, retaining volumes.

### Phase 4 process lifecycle

Native status and stop now authenticate to a loopback control socket owned by the running launcher. Only the launcher sends signals to processes it created; stale records are removed only when the recorded process is absent. A live unresponsive record produces a safe error. Docker status and stop address only the repository's Compose project and preserve volumes. Linux Cloud smokes started a temporary database stack, confirmed status, rejected repeated startup, requested stop, and verified restart handoff to a new launcher. Both launchers exited 0 and removed state. PowerShell wrappers were added but remain untested on Windows.

### Phase 4 database migration reliability

Native startup inspects an existing SQLite file read-only for Alembic revision and required users table. A current schema skips backup and migration; fresh, unversioned and pending schemas use the existing exclusive migration lock and recheck readiness afterward. Existing files receive a consistent online backup first, including WAL commits. The launcher classifies migration locks, file access, disk exhaustion and unknown revisions without emitting raw tool output. Backup files are Git ignored. [Recovery guidance](deployment/DATABASE_RECOVERY.md) explains safe next steps. Linux Cloud smokes confirmed zero backups for a current schema and one backup plus retained synthetic data for a pending migration. Fourteen focused DX tests pass, including synthetic revision mismatch and secret redaction.

### Phase 4 lightweight native mode

The [development capability matrix](deployment/DEVELOPMENT_CAPABILITIES.md) identifies working SQLite flows, local in-process jobs, optional provider integrations and features requiring the full PostgreSQL/pgvector/Redis/RabbitMQ/Celery stack. Native startup now rejects a Celery job configuration without a worker and checks explicit OpenAI and embedding settings before launching. A representative native backend suite passed 69 tests across identity, work, collaboration, knowledge, AI, repository jobs and analytics; Ruff and mypy passed. This does not enable a production fallback or equate deterministic demo embeddings with semantic embeddings.

### Phase 4 service error recovery

The shared frontend error notice now maps database, background worker, AI provider, repository, semantic search and generic 5xx failures to bounded user messages. Network loss has a connection hint; development builds may show the local doctor command, while production hides internal setup guidance. Existing validation errors remain specific. Three new unit cases cover redaction and classification; 13 frontend tests and the TypeScript/Vite production build passed.

### Phase 4 dependency installation reliability

The native launcher validates a Node release compatible with the frontend lockfile, verifies backend imports and the complete npm package tree, and never installs unless `--install`/`-Install` is given. Fixed error categories cover Windows file locks, disk exhaustion, TLS trust and engine mismatches without printing raw package tool output. [Recovery guidance](deployment/DEPENDENCY_RECOVERY.md) retains security controls and uses module-based Python entry points. Sixteen focused DX tests, Ruff and mypy pass on Linux Cloud. Windows remains unexecuted.

### Phase 4 synthetic demo initialization

Native `--seed-demo`/`-SeedDemo` explicitly prepares an ignored local mail capture and private random credentials, then invokes the existing API seed after readiness. It rejects production or live AI and uses no real external repository or paid provider. Two Linux Cloud runs against one disposable SQLite database both completed and preserved one synthetic workspace, project and review, four issues and two sprints. The [five-minute walkthrough](DEMO_WALKTHROUGH.md) uses the real seeded UI. Seventeen focused DX tests and Ruff pass.

### Phase 4 startup logging and diagnostics

The launcher records timestamped mode, dependency, migration, backend/frontend readiness, PID and safe failure events in an ignored startup log with 2 MiB rotation. The existing API/Vite logs rotate too. `scripts/report.py` writes a reviewable JSON report using read-only doctor findings and the checkout SHA, without configuration values or raw logs. A Linux Cloud startup produced the expected event sequence; a report with a sentinel secret produced 21 findings and omitted the secret. Nineteen focused DX tests, Ruff and mypy pass. The [diagnostics guide](deployment/LOCAL_DIAGNOSTICS.md) explains privacy limits.

### Phase 4 low-resource development

Added a read-only footprint utility that lists this checkout's generated dependency, build, test and log sizes without following symlinks or deleting data. Linux Cloud file bytes were 243 MiB backend environment, 207 MiB frontend dependencies and 1.5 MiB frontend build; Docker reported about 1.67 GB images, 966 MB build cache and 122 MB volumes across its daemon. The [resource guide](deployment/LOW_RESOURCE_DEVELOPMENT.md) marks these as Cloud observations and explains why native mode uses fewer services. An isolated test verified that a synthetic database and generated files remain intact.

### Phase 4 hosted browser regression repair

Hosted `d135334` backend/frontend jobs passed, but both integration jobs failed the unchanged workspace Playwright assertion that an injected 503 `Synthetic save failure` remains visible after a failed board move. The generic service-error fallback hid it. Added a bounded public-detail rule that retains the synthetic phrase while excluding paths, URLs, credential-like text and long details. The unchanged workspace browser workflow passed 1/1 in 45.8 seconds on Linux Cloud using the full synthetic mail/embedding Compose stack and matching `localhost` origin. Frontend unit tests and production build pass. Recheck hosted exact-SHA CI after push.

### Phase 4 Compose readiness

The frontend now waits for backend health and has its own in-container HTTP health check, bypassing the Cloud proxy for loopback. The shared Docker launcher also requires a Celery worker ping before reporting success. Compose config parsed, and a full Linux Cloud launcher startup on port 18789 passed with a temporary BuildKit CA secret overlay. Frontend health was `healthy`, worker ping returned `pong`, and launcher stop preserved volumes. The full local browser sweep passed 15/16; the one account registration was rate-limited after prior focused runs on the same stack. The focused workspace workflow passed separately; security limits and assertions are unchanged.

### Phase 4 automated startup failures

Added focused cases for unsupported Python, low disk, missing tools/locked dependencies, migration failure redaction, backend timeout and frontend early exit. The [startup failure matrix](testing/STARTUP_FAILURE_MATRIX.md) maps these to prior SQLite, port, lifecycle, space-path and secret tests. Twenty-five focused DX tests, Ruff and mypy pass on Linux Cloud. Real Windows execution remains pending the new hosted runner job.

### Phase 4 Windows CI smoke definition

Added a focused hosted Windows native job with PowerShell 5.1, Python 3.12, Node 24, locked dependency installs, the DX test suite, production frontend build, doctor, temporary SQLite migration and backend/frontend HTTP checks, plus status, stop and post-stop schema preservation. The [CI contract](testing/WINDOWS_NATIVE_CI.md) separates runner verification from the user's physical laptop. YAML parsing passed locally; the hosted job has not executed yet.

### Phase 4 hosted Windows setup correction

At `19b8200`, the hosted Windows job failed before running commands because its pinned `actions/setup-node` SHA was unresolvable. Corrected it to the SHA already used by the passing frontend job. Linux backend and frontend regression remains in progress; no Windows runtime claim yet.

### Phase 4 comprehensive local regression

On Linux Cloud, `uv sync --frozen` and `uv run pytest -q --cov=app` passed 192 tests at 91% application coverage. `uv run ruff check app tests migrations` and `uv run mypy app --ignore-missing-imports` passed. `npm ci` passed using a writable Cloud cache after the default `/home/agent/.npm` path was unavailable; `npm test -- --run` passed 13 tests and `npm run build` passed. The default-cache failure is environment specific. Browser and hosted exact-SHA outcomes are tracked separately.

### Windows doctor diagnostic follow-up

At `aabe155`, the hosted Windows job reached its PowerShell smoke step after successful dependency installation, focused tests and build. At `649148d`, stage annotations identified the doctor as the failure. Added annotations for the doctor's sanitized FAIL finding names/details so the next run can distinguish a runtime, dependency, configuration, database or port issue without printing private values.

### Phase 4 browser and Windows interpreter follow-up

A fresh isolated Linux Cloud Compose stack with synthetic mail and deterministic vectors passed all 16 Chromium Playwright workflows in 3.0 minutes. This includes the workspace test that earlier encountered a shared-stack registration rate limit. No rate limit or assertion changed. Hosted Windows `dd4f3f1` failed only its PowerShell smoke after setup, locked installs, focused tests and build passed; the sanitized doctor finding was Python 3.15.3. Shared PowerShell interpreter selection now prefers a supported PATH Python and falls back to explicit supported launcher versions. Await an exact-SHA hosted run before claiming Windows runtime compatibility.

### Phase 4 hosted Windows smoke passed

Push run `52209121857` passed `windows-native` on exact SHA `5754e2623e355c78f314a4d143b73aab14c49d23`. It exercised locked installs, focused DX tests, frontend build, PowerShell doctor/start/status/stop, HTTP readiness and SQLite schema preservation with spaces in the path. This verifies only the GitHub Windows runner. Local Linux Cloud full browser regression passed 16/16. Final documentation checkpoint CI remains pending.

### Phase 4 release documentation correction

The release checklist now points to current draft PR #5 and describes Phase 3's mocked GitHub OAuth identity-link flow accurately. The feature matrix's regression row records the executed 192/13/16 local counts while retaining broader acceptance as open. No application logic changed.

### Phase 5 release reconciliation

Created `feature/v1-release-readiness` from verified Phase 4 SHA `0e70e8fb89ea06ddeb36e8ba7f1108ec84a986b4`. PRs #2–#5 remain open and stacked; main remains at `0bf099e`. Source review found private development capture for reset/verification, but no transactional SMTP sender or durable outbox. GitHub PR listing and bounded changed-file reads exist; AI PR summary/test suggestion workflow does not. The release plan separates implemented, partially verified, missing and external acceptance. Documentation-only checkpoint; link and diff checks precede push.

### Phase 5 transactional mail work

Migration 230 adds an encrypted transactional outbox. Account verification/reset and workspace invitations enqueue within their existing database transactions when SMTP is configured. The Celery worker/scheduler now perform bounded TLS-only SMTP delivery with attempt/lease recovery and sanitized errors. The isolated fake-SMTP tests cover encryption, single-use token handling, retries and canceled invitations. Native demo seeding continues to use private capture; live SMTP has not been contacted. Production configuration requires SMTP host/from and continues to reject file capture. See [mail architecture](integrations/TRANSACTIONAL_EMAIL.md). Run full regression and exact-SHA hosted checks before treating this as verified.

The complete local Linux backend run passed 197 tests at 90% application coverage after the migration-head assertion was updated to compare the doctor's parser against Alembic's actual head, including new revision 230. Six focused synthetic mail tests pass (the retention case was added after the full suite began). Ruff and mypy pass. The frontend's 13 tests and production build pass. A disposable SQLite database upgraded to 230, downgraded to 220 and re-upgraded to 230; Compose configuration parses. Hosted exact-SHA integration and live SMTP acceptance remain pending.

### Phase 5 PR intelligence checkpoint

The read-only PR analysis endpoint reuses authorized connected-repository reads, caps selected diff excerpts, rate-limits requests, requires explicit consent for external AI and rejects likely credentials before any external call. Draft answers must cite supplied files; existing provider review findings are tied to changed lines, with no code push/approval/merge. The frontend adds status filtering and an accessible analysis panel. Four focused synthetic API tests pass; the existing repository Chromium journey with its new PR assertions passed 1/1 on a fresh native database in 38.1 seconds. TypeScript/Vite build passed. No paid AI or private GitHub call was made. See [PR intelligence](integrations/PR_INTELLIGENCE.md). Run full regression and hosted exact-SHA checks after this checkpoint.

The PR analysis follow-up adds the read-only `/pulls/{number}/analysis` endpoint and responsive panel. It screens likely secrets before external provider calls, requires citation-valid output, caps input/output and rate limits per user. Synthetic API coverage checks tenancy, no-consent, invalid citations, secret rejection and changed-line findings; the repository browser flow passes with the new panel. Latest local full regression is running; previous mail checkpoint hosted push/PR runs 52245166626 and 52245194896 both passed before this follow-up.

### Phase 5 exact-SHA reconciliation and operational rehearsal

PR-analysis SHA `75f7a7f4c748a9e16eee9380dd23c301821107d8` passed push run `52261450435` and PR run `52261458761`, each with backend, frontend, Windows native runner and Docker integration success. The local fresh Linux Cloud run passed 202 backend tests at 91% coverage, 13 frontend tests, Ruff, mypy, production build and all 16 isolated Chromium journeys. The earlier session's unfinished full backend result was not assumed. Python lockfile audit and production npm audit reported no known vulnerabilities. This is tool output on installed versions, not future advisory or image-scan clearance.

An isolated same-service PostgreSQL custom-format restore passed matching counts, migration and vector extension. A private ephemeral-CA SMTP fixture verified the real Celery worker's STARTTLS delivery, generic-error queued retry after one synthetic SMTP rejection and successful second attempt. No external message was sent. A bounded 120-issue/24-request/four-client PostgreSQL API timing sample and its limitations are recorded in [release acceptance](testing/RELEASE_ACCEPTANCE.md).

### Phase 5 workspace notice signal

The notification bell now listens for an authenticated workspace WebSocket revision/visible-total/unread signal and refetches the durable scoped REST inbox. Server snapshots recheck current session, membership and private-event visibility every five seconds; control frames, reconnects and REST fallback are bounded. Focused API/collaboration tests passed 14/14, including duplicate events, read transitions, tenant separation, private-grant revocation and invalid control frames. The modified two-browser collaboration workflow passed 1/1 on a fresh PostgreSQL stack, including a non-channel assignment while the recipient was on Overview. The post-correction full backend suite passed 206 tests at 91% application coverage; Ruff, mypy, 13 frontend unit tests and production build passed. After rebuilding the final frontend image, the full isolated Docker Chromium suite passed 16/16, including the collaboration workflow, on the final protocol. Isolated PostgreSQL checks passed failed/stale migration readiness, pool saturation with sanitized 503/recovery, connection-refusal recovery and a real worker SIGKILL/redispatch/fenced completion. Prometheus scrape/configuration and Grafana dashboard provisioning passed; Grafana datasource health returned an upstream 403 in the managed Cloud and the full monitoring check did not pass. Commit `27b891689c1670f06739ab0122d1662dcc473107` passed exact-SHA push run `52332422575` and PR run `52332433192`, including backend, frontend, hosted Windows native and Docker integration. Connection-population load, full assistive-technology acceptance and live provider operation remain open.

### Zero-budget portfolio preparation

The user requested a genuinely usable public portfolio demo with strict ₹0 hosting and no card. The [deployment audit](deployment/ZERO_BUDGET_PORTFOLIO.md) identifies the full Docker topology's broker/worker dependencies and a restricted Free-tier candidate. Official Cloudflare Pages/Workers and Neon plans/pgvector source snapshots were checked on 2026-12-29; the Render Free page returned HTTP 403 and no account exists, so deployment is blocked at provider verification. No external service was provisioned.

Implementation adds `APP_ENV=portfolio` with HTTPS, PostgreSQL TLS, stable signing key, synthetic guest and no SMTP/capture; Pages `/api/v1` REST proxy and direct WSS configuration; a dynamic Render port entry point; read-only guest enforcement; and an optional synthetic viewer in the existing local-only seed. Public registration and password login are closed; the guest cannot write or start jobs, and the complete local Docker stack is preserved. The isolated local seed ran twice after migrations. Full backend passed 210 tests at 91% coverage; a final startup-sanitization and logout focused 5/5 run passed afterward. Ruff/mypy passed. Fifteen frontend tests and ordinary/portfolio builds passed; the Pages proxy tests check fixed-host forwarding, cookie/path/query preservation, unsafe-origin rejection and bounded cold-start response. A Chromium smoke checked the portfolio landing and signup redirect. Hosted exact-SHA checks are pending; no real Render/Neon/Cloudflare connection has been tested.

The first exact-SHA portfolio CI at `b4eee8504ef62e3058c4557aef450a721c491d67` passed backend, frontend and hosted Windows in push `52468822266` and PR `52468828862`; both integration jobs failed at the tracked-patch history scan before starting services. Local reproduction found one generic-key match on the synthetic Settings fixture, not a real credential. The test now builds the fixture value at runtime, and the scanner config contains a narrow allowance only for that already-pushed synthetic historical line. The same pinned Gitleaks invocation passed locally on full history. Await new exact-SHA hosted integration after this correction.

The corrected `cc35a43bea669f03d0c7af3620f06f301fa03163` passed hosted push `52469605213` and PR `52469611366`: backend, frontend, Windows native and full Docker integration succeeded, including the tracked-patch history scan. This is source/CI acceptance only. No free-provider account, Neon database, Render service, Pages site or public browser acceptance exists yet.
