# Continue DevCollab AI

## Phase 3 encrypted repository credentials (current local checkpoint)

Added optional `credential` connections for manager-supplied fine-grained GitHub read tokens, encrypted with an externally supplied Fernet key ring. Migration 210 stores only ciphertext, key ID, expiry and revocation state; the browser receives only status/expiry. Existing fixture/public/configured modes remain. Replacement validates a new snapshot before publication; expired/revoked/missing-key reads fail closed and preserve the last snapshot. Local revoke erases ciphertext, and disconnect cascades deletion. Worker indexing rechecks current credential state. See [credential provisioning and rotation](integrations/GITHUB_CREDENTIALS.md). The 20 focused GitHub/indexing tests and full backend 159/159 with 91% coverage pass; Ruff, mypy, disposable Alembic upgrade to revision 210 and Compose config pass. No live GitHub token or private repository was used. Push only after the OAuth SHA clears hosted checks, then check this exact SHA. Next add authorized discovery/branch selection and premium connection controls.

## Phase 3 GitHub identity link (current local checkpoint)

Implemented an identity-only GitHub OAuth App authorization path with short-lived hashed state/cookie binding, S256 PKCE, exact configured redirect, live initiating-session recheck, single-use callback, bounded fixed-host provider calls, unique numeric GitHub identity ownership and local unlink/reconnect. The exchanged token is discarded and nonempty scopes are rejected; it never grants workspace repository access. See [GitHub authorization](integrations/GITHUB_AUTHORIZATION.md). Local verification passed 30 focused backend tests, full 156/156 with 91% statement coverage, Ruff, mypy, Compose configuration and a disposable Alembic upgrade to revision 200. No real GitHub account or credential was used. The scan-compatibility correction must pass hosted checks before pushing this milestone; then verify the OAuth SHA separately. Next add encrypted installation/repository grants, with authorization rechecks before reads and jobs.

## Phase 3 external integrations audit

Created `feature/external-integrations` from verified Phase 2 head `8c5165afc9b96dd2c9456dc3aec495140608270d`; draft PR #3 still depends on draft PR #2. [The integration architecture audit](integrations/INTEGRATION_ARCHITECTURE.md) maps existing configured read-only GitHub access, signed webhook receipt, durable indexing, in-app notices and development mail capture to the Phase 3 gaps. The focused GitHub, indexing, notification and identity baseline passed 28/28 tests; the documentation diff passed whitespace review. No live GitHub, SMTP or AI call was made. Next verify the current official GitHub authorization contracts, then implement identity linking and per-connection credential storage with mocked providers. Preserve the existing server token/fixture modes and avoid merging earlier PRs.

The audit SHA `cf41b21` passed hosted backend/frontend, but both integration runs stopped at the tracked-history Gitleaks scan. The scanner's `generic-api-key` rule matched an audit sentence describing encryption key metadata. The first exception SHA `f6bcfad` used a configuration syntax accepted by newer Gitleaks but not CI's pinned v8.24.3. The second `5694bf6` used that version's syntax, but CI's isolated scanner container did not mount the repository config. The workflow now mounts `.gitleaks.toml` read-only and passes it explicitly, keeping the pinned binary, full history scan and default rules. The pinned local scan passes with the explicit config. Verify this workflow correction's hosted SHA before advancing the OAuth milestone. No secret was found in the audit patch.

## Phase 2 AI engineering handbook (current local checkpoint)

Added [AI engineering handbook](learning/AI_ENGINEERING_HANDBOOK.md) with implemented architecture and request-sequence diagrams, 25 code-linked concepts, four walkthroughs and 40 practical interview questions/answers. It distinguishes demo infrastructure verification from live provider quality and documents the current authorization, streaming, preview and evaluation boundaries. Documentation paths and diff whitespace were checked. Hosted code checks for preceding checkpoints remain in progress; the handbook is a separate documentation slice.

## Phase 2 AI studio status and browser fixture correction (current local checkpoint)

The assistant header now reflects the actual configured provider, and controlled-tool forms show operation-specific progress/success while retaining selected context. Frontend 13/13 and production build pass; local Chromium knowledge and tool journeys pass 3/3 with mobile width/axe checks and inspected screenshots. See [AI frontend experience](ai/AI_FRONTEND_EXPERIENCE.md). The earlier review-to-draft SHA `35b7e2f` passed hosted backend/frontend but both integration runs failed before that workflow: the workspace registration was the sixteenth browser registration in a five-minute bucket capped at 15. The tool browser tests now share one registered account while retaining separate workspaces and assertions; correction `84a451d` is pushed, with hosted checks pending. Do not raise or bypass the security rate limit.

## Phase 2 AI security review (current local checkpoint)

Added a [trust-boundary review](ai/AI_SECURITY_REVIEW.md) and a negative agent test showing that unconsented or detected-secret tasks stop before a mocked external provider, while an injected knowledge document remains search data rather than a tool instruction. Focused agent tests pass 4/4; full backend 151/151, Ruff and mypy pass. Existing preview expiry/revocation, scope, citation and rendering regressions are mapped in the review. Hosted checks remain. The secret filter and citation support checks retain documented limits.

## Phase 2 durable assistant active-request cap (current local checkpoint)

`ASSISTANT_MAX_ACTIVE_REQUESTS` now bounds queued/running durable generations per user (default 8, accepted 1–20). PostgreSQL user-row locking serializes admission; identical keys still replay at capacity, and retry requires a free slot. Existing attempt fencing, cancellation, consent and context checks remain. The focused assistant suite passes 22/22, full backend 150/150, Ruff and mypy pass. Hosted checks remain. See [request reliability](ai/REQUEST_RELIABILITY.md). The limit applies to durable assistant requests; broader load and failure injection remain open.

## Phase 2 AI metrics (current local checkpoint)

Added bounded Prometheus histograms for keyword/vector/hybrid retrieval, one-step planning, OpenAI completion/streaming and synchronous embedding; counters for agent and confirmation outcomes; and a SQL-backed durable assistant status gauge. Labels exclude prompts and identifiers. The synthetic evaluation test scrapes protected `/metrics` and checks expected samples and absent query/ID text. The first full run caught an extra simulated deadline-clock read in the metric wrapper; timing now uses a separate performance clock and the unchanged test passes. Final full backend 149/149, focused 42/42, Ruff and mypy pass. See [AI observability](ai/AI_OBSERVABILITY.md). Token usage and production alert thresholds remain open.

## Phase 2 review finding to issue draft (current local checkpoint)

The review page now offers an authorized shortcut that prefills the existing controlled issue tool with finding evidence and remediation. The user still chooses a project, inspects a private preview and explicitly confirms; the browser journey checked prefill, preview and discard without creating an issue. Frontend 13/13 and production build pass; the full workspace Chromium journey passes with existing theme/mobile/axe assertions. See [connected developer workflows](ai/DEVELOPER_WORKFLOWS.md). This is a first productivity slice; dedicated pull-request and function-targeted journeys remain open.

## Phase 2 synthetic AI evaluation (current local checkpoint)

The new [AI evaluation corpus](ai/AI_EVALUATION.md) exercises real API authorization, demo agent selection, indexed repository and knowledge retrieval, project and workspace isolation, unanswerable context, prompt-injection data, citation references and preview-only drafting. The deterministic local run passed 9 retrieval cases and 3 tool tasks, with recall@5 1.000, precision@5 0.958 and MRR@5 1.000; p95 TestClient API latency was 51.5 ms. Full backend 149/149, Ruff and mypy pass. These are synthetic infrastructure measurements, not live model quality. The optional live provider gate remains pending credentials and explicit spending authorization. Preserve this as a separate milestone after controlled-agent CI.

## Phase 2 controlled one-step agent (current local checkpoint)

Added one bounded provider proposal over the existing server-authorized tool allowlist. Selected project, membership, argument schemas, rate limits and write permissions are revalidated; a proposed draft remains a private preview until explicit confirmation. The panel exposes the task, context and external-provider consent and clears stale previews after read-only results. See [controlled agents](ai/CONTROLLED_AGENTS.md). Full backend 148/148, Ruff, mypy, frontend 13/13 and build passed. Both focused local Chromium tool journeys passed, including project-scoped search, explicit confirmation, 390 px width and full-page axe; desktop and mobile preview captures were inspected. Hosted checks remain. No live provider call or main change. Phase 2 developer workflows, reliability, safety, evaluation and release work remain open.

## Phase 2 review evidence validation (current local checkpoint)

External structured review findings now require an exact source excerpt, drop duplicates and clear unsupported line numbers before publication. The review page shows category, confidence, observed evidence and remediation in the existing card layout. See [review evidence](ai/REVIEW_EVIDENCE.md). Focused review tests 29/29, full backend 144/144, Ruff, CI-style mypy, frontend 12/12 and build pass. Commit this slice separately; push only after the citation head has its own hosted result. Durable review controls and demo provider remain unchanged.

## Phase 2 verified citation references (current local checkpoint)

Completed assistant answers now resolve bracketed source numbers against the exact retrieved IDs and reject out-of-range citations before persistence. Durable generation rechecks source existence and archive state even in workspace mode. Assistant Markdown links render as text, and the UI marks server-verified cited source cards. See [verified citations](ai/GROUNDED_CITATIONS.md), including the explicit partial-stream limitation. The full backend 143/143, Ruff, CI-style mypy, frontend 12/12 and build passed locally. The corrected context/ingestion head passed both hosted runs; the hybrid commit is pushed and its exact-SHA checks are pending. Push this citation checkpoint after the hybrid checks complete.

## Phase 2 bounded hybrid retrieval (current local checkpoint)

Hybrid assistant retrieval now fuses at most ten scoped keyword candidates with five scoped vector candidates, deduplicates source IDs and returns five ranked sources. It uses the same project/repository boundary and requires fresh external embedding consent on retry. The frontend exposes the mode only when vectors are configured and keeps selected-document context keyword-only. The actual PostgreSQL/pgvector integration script now checks associated, unrelated and unlinked project cases. See [hybrid retrieval](ai/HYBRID_SEARCH.md). Focused backend 28/28, full backend 140/140, Ruff, CI-style mypy, frontend 11/11 and build pass. Await the corrected context/ingestion head's exact-SHA CI before pushing this checkpoint.

## Phase 2 context selector mobile correction (current local checkpoint)

The `79a54e6` context checkpoint passed hosted backend/frontend jobs and durable service verification, but both exact-SHA integration runs failed at the assistant's 390 px width check: the new unwrapped context hint expanded the page to 593 px. The composer now uses two bounded columns above 600 px and one column on mobile; labels, selects and hints shrink and wrap. The focused knowledge Chromium workflow passes locally with added 390 px project/document selection, full-page axe/width checks and the original conversation assertions. The temporary full-page mobile capture was inspected. Frontend 11/11 and build pass. Do not treat the failed CI runs as green; verify the corrected exact-SHA runs after push.

## Phase 2 source-aware ingestion (current local checkpoint)

The existing repository snapshot publisher now splits Markdown at headings and common code at declarations, subject to 35-line/6,000-character bounds. It retains real source line numbers and adds a path-derived language hint to retrieval. Snapshot format 2 refreshes old chunks at the same commit; vector results use the same source metadata and an empty project skips external embedding work. See [source-aware ingestion](ai/SOURCE_AWARE_INGESTION.md). Focused indexing, GitHub, embedding and durable job tests passed 19/19; full backend 138/138, Ruff and CI-style mypy passed. Verify the previous context commit's exact-SHA hosted integration before pushing this checkpoint. PostgreSQL/pgvector quality and embedding for project documents/issues/sprints remain open.

## Phase 2 project-scoped assistant (current local checkpoint)

The assistant now supports workspace, project, repository and selected-document contexts. Durable requests and completed conversation turns persist the selected IDs; keyword and vector search apply the appropriate source boundary, with project keyword search also covering its issues and sprints. Prompt history includes only turns from the same context. Project access and selected sources are rechecked during streaming. The composer exposes the four modes using real project, repository and document APIs. See [assistant context](ai/PROJECT_ASSISTANT_CONTEXT.md). The first project-only commit `5c035be` passed backend CI, but its frontend unit job caught a non-array project test response; the current changes guard that state. The complete backend 135/135, Ruff, CI-style mypy, frontend 11/11 and build pass locally. Check exact-SHA hosted CI after the next push. Continue with RAG citation quality. No paid calls or main changes.

## Phase 2 bounded provider contract (current local checkpoint)

The existing OpenAI adapter now validates configured model/output bounds before network I/O, respects short numeric rate-limit hints with at most three status-based attempts, returns generic busy/timeout/malformed errors, and normalizes malformed or timed-out streaming frames. Stream generator cancellation closes the provider response. Defaults remain deterministic demo/disabled embeddings; no live call was made. [Provider configuration](ai/PROVIDER_CONFIGURATION.md) documents staging activation and remaining usage/quality limits. The full backend suite passed 130/130 before the last test-only addition, and final provider-validation passed 24/24 afterward. Ruff/mypy, frontend 11/11 and production build passed. Check exact-SHA CI after pushing. Phase 1 PR #2 remains a draft dependency of Phase 2 PR #3.

## Phase 2 AI architecture audit (current)

`feature/advanced-ai-intelligence` begins at verified Phase 1 head `2a36aa6990c663f6352d1df3197fbabeef0ff62b`; both exact-SHA hosted runs passed. Phase 1 PR #2 is still draft and unmerged, so Phase 2 depends on it and must not modify `main`. The new [AI architecture audit](ai/AI_ARCHITECTURE_AUDIT.md) maps provider, embedding, indexing, retrieval, assistant, review, controlled tools, retention, security and UI paths against the current source. Its focused assistant/review/provider/embedding/tool regression passed 33/33 locally. Next implement the provider contract slice with mocked tests, then project-scoped assistant context. No paid provider calls. Earlier frontend sections below are historical checkpoints, not Phase 2 completion evidence.

## Premium frontend v2 board theme contrast (current)

The `947f499` PR run `51525591796` passed backend, frontend and all 15 browser workflows. Its push run `51525583765` passed backend/frontend and 14 browser workflows; the workspace journey's axe scan caught a 3.24:1 intermediate lane-title contrast while switching to dark mode. The board lane background had a 220 ms color transition while its text changed immediately. Removed only the lane background-color transition, keeping its border/shadow feedback and all drag, keyboard and selector behavior. The affected workspace journey passed twice locally after this change; production build passed. Push this correction together with the already committed unavailable-conversation visual follow-up and check both exact-SHA hosted runs. No backend or authorization change.

## Premium frontend v2 collaboration revocation recovery (current)

Tablet shell SHA `f13fc9aff1a1fa1fb11c4dcaec8c9afb736cd5c6` passed push run `51524084371`; PR run `51524095200` passed backend/frontend and 14 of 15 browser workflows, but its private-channel revocation check timed out waiting five seconds for the recipient's status. The channel list refreshes every 30 seconds while the socket checks permissions on a two-second poll, so either can update first. The UI previously fell back to a public channel when a selected private channel disappeared, hiding the generic revocation status. It now keeps an explicitly selected unavailable conversation in a generic status state; it does not show its name or messages. The browser test waits for and checks the DELETE 204, immediately checks recipient message access returns 404, then retains the status and private-message absence assertions with a 15-second socket wait. It also checks a stale private deep link after revocation. No authorization rules, retries or security assertions were weakened. Focused collaboration Chromium passes locally; frontend unit tests and build pass. Verify this fix's exact-SHA hosted checks after push.

The generic unavailable state now has a heading and a direction to choose another available channel, using the same thread surface on socket closure and a stale selection. The [390 px dark screenshot](assets/liquid/premium-v2-after/private-channel-unavailable-dark-390.png) was inspected; full-page axe and width checks pass. The focused two-browser journey still passes after this visual refinement. Verify its exact-SHA hosted checks after push.

## Premium frontend v2 issue editor grouping (current)

The issue detail form now gives status and priority a compact, named Workflow group and separates optional planning fields in a named group. At 320 px, planning fields use one column so the date input is not squeezed. The existing workspace Chromium journey passed, including issue save, safe markdown preview, dependency handling, drawer focus return and mobile axe; the sprint touch journey passed with an added keyboard focus/dock clearance assertion. A separate synthetic real-API capture covered the drawer at 320 px light, 390 px dark and 1440 px light, with zero full-page axe findings or page overflow. The command-palette journey also passed at all ten specified widths, including 320 px. Frontend unit tests 11/11 and production build pass. See [the audit](testing/PREMIUM_FRONTEND_V2_AUDIT.md#issue-editor-grouping). Verify this checkpoint's exact-SHA hosted checks after push. No backend or permission predicates changed.

## Premium frontend v2 tablet shell checkpoint (current)

On `feature/premium-frontend-v2`, the desktop rail now scales from 220 px at 1024 px to 188 px at 768 px, with smaller shell padding and gap below 900 px. The project work area measures 529 px at 768 px in the rendered synthetic fixture. Four light/dark project captures at 768/1024 px were inspected; all passed full-page axe, width and navigation-label clipping checks. The existing command-palette/navigation Chromium journey passed with a new 768 px rail/work-area assertion, as did 11 frontend unit tests and the production build. See [the v2 audit](testing/PREMIUM_FRONTEND_V2_AUDIT.md#tablet-shell-checkpoint). No backend, auth, project API or dashboard behavior changed. Keep draft PR #2 open; check this checkpoint's exact-SHA CI after push. Continue the rest of the shell/mobile dock and task hierarchy work.

## Premium frontend v2 shared disabled controls (current)

After the state correction, the shared button disabled treatment retains a readable semantic color and opaque surface. The repository's embedding action explains whether indexing, vector storage or provider availability prevents use. The existing repository browser journey passes with the new capability-dependent assertions, preserving its citation, association, disconnect and stale-link checks; light/dark axe and 390 px width checks pass. Focused collaboration and 54-issue pagination journeys also passed with their existing assertions. Reviewed [desktop light and mobile dark captures](testing/PREMIUM_FRONTEND_V2_AUDIT.md#shared-control-follow-up). Frontend 11 unit tests and production build pass. State-correction SHA `c12c93e862158fa6f2982ef485c0b523c6836be9` passed push run `51521623833`; PR run `51521631711` failed one browser test because repository connection was read before its POST finished. The following test change waits for and asserts the 201 response, then retains all existing list, source, association and disconnect assertions. It passed locally. Verify the new exact-SHA hosted checks after push. Continue shared primitive consistency and then shell/navigation work; preserve PR #2 as draft.

## Premium frontend v2 state correction (current)

Audit checkpoint `c384e1a3b52c51c49b1e510b6ea1177b5eb9bb32` is pushed on `feature/premium-frontend-v2`; hosted push `51520544755` and PR `51520576578` runs passed. Draft PR #2 targets `main` and must not be merged without approval. The next checkpoint fixes the three structural findings from the new audit: initial/workspace loading headings and main landmark, a heading for workspace request failure, and a section in place of the empty-workspace nested complementary landmark. The [after-state evidence](testing/PREMIUM_FRONTEND_V2_AUDIT.md#first-correction-checkpoint) has zero axe findings or width overflow across five 390 px states. Existing account and workspace Chromium journeys pass with the new state assertions, as do 11 frontend unit tests and the production build. Its push check passed; the PR test race is described above.

## Premium frontend v2, Phase 1 audit (current)

PR #1 merged the prior 78-commit development branch into `main` at `0bf099eea3d1d19109822e7adf9580ee2f7b140f`; its push Actions run `51338858648` passed. The previous `feature/devcollab-initial-platform` branch remains available. New frontend work is on `feature/premium-frontend-v2`, created from that exact main merge, without rewriting either branch. Sections below that call PR #1 draft or main unchanged describe their historical checkpoints.

The first v2 checkpoint is a [fresh route and state audit](testing/PREMIUM_FRONTEND_V2_AUDIT.md): 162 normal screenshots across 27 public/authenticated route variants, 390/768/1440 px and both themes, plus four 390 px loading/empty/error samples. Normal states had no page overflow, broken images, page errors or axe violations. Three state-specific structural axe cases remain open and are the next repair priority. The TypeScript/Vite production build, 11 frontend unit tests and focused landing Chromium workflow passed locally. Baseline bundle and local Vite lab timing results are documented in the audit. Keep the audit fixture SQLite database and browser state under `/workspace/scratch/premium-v2-audit`; do not commit its session or mail capture. Current frontend test servers may not survive a session restart. No live providers were called.

Continue with the P0 state accessibility corrections, then shared components and shell. Preserve the existing backend authorization, request idempotency, consent and test assertions. Run relevant checks, update this handoff and `docs/DEVELOPMENT_PROGRESS.md`, then commit/push each coherent milestone and inspect its exact-SHA Actions result. Do not merge the new PR without user approval.

## Aurora compact issue-filter checkpoint (2026-12-23)

The issue list and board keep search visible on compact screens and put priority, status, sprint, sort, type, assignee, label and assigned-to-me controls behind a Filters button. Its count exposes active selections when collapsed; `aria-expanded` and `aria-controls` identify the panel. The existing 54-issue pagination browser journey passed after checking selected-priority persistence through mobile collapse/expand and return to desktop, plus mobile scoped axe and width. Three 390px screenshots are reviewed in [the audit](PREMIUM_FRONTEND_AUDIT.md). All 11 frontend unit tests and the production build passed. This is a narrow visual milestone; preserve all existing server filters, issue counts, and permissions. Continue larger-list keyboard/touch acceptance and remaining route/theme review. The preceding touch-board SHA `140a4d26e1546f1969bdb6caf2c269d5202fa09d` passed hosted push `51334372064` and PR `51334386184` runs. Check this new checkpoint's exact-SHA CI after push.

## Aurora emulated-touch board checkpoint (2026-12-23)

The existing sprint browser workflow now opens the same authenticated project in a 390px emulated-touch Chromium context. It taps the board's status control, persists a backlog-to-todo move, reloads, taps the issue drawer, and checks the stored issue status and scoped board axe results. This adds no extra registration to the hosted suite. A separate rendered fixture found a 4.44:1 light-theme high-priority pill; the light warning token was darkened and the final [mobile board screenshot](assets/liquid/aurora-touch/board-after-touch-390.png) has no page overflow or scoped axe violation. This verifies emulated taps and the existing selector alternative; physical-device drag and assistive-technology testing remain open. The prior repository checkpoint `c0c4fe66b8b1ad2cb29b2303401c473a4e887a8f` passed both hosted push `51296628813` and PR `51296640102` runs.

## Aurora repository recovery checkpoint (2026-12-23)

After dashboard checkpoint `8ef3e70fdc65e7918966108b0dcde08c26efc3b3`, direct repository links now provide Show all repositories. When a connection has been removed, access changed, or its service fails, the selected view shows a generic error with Retry. Returning to the connected list clears only the repository query and focuses its visible label. The existing repository browser workflow passed valid-link navigation, disconnect, stale-link recovery, indexing, citation search, project links, and cleanup. A rendered 390px dark error state had no overflow or scoped axe violations. See [Aurora repository screenshots](PREMIUM_FRONTEND_AUDIT.md). Continue large-list keyboard and touch checks, compact error states in knowledge and collaboration, and all-route visual acceptance. Keep the separate project-scoped assistant requirement open.

## Aurora dashboard journey checkpoint (2026-12-23)

After the shell commit `238cf188d9227add43638ada4ffae2f415815741`, the overview now opens the existing project form through `/projects?create=1` for roles already permitted to create projects. Viewers still receive the project list action. The assigned-work metric links to the existing workspace-scoped My Work page. Project form state follows the URL; closing or saving clears the query and the name field receives focus. The existing onboarding and API rules remain unchanged. Desktop and mobile synthetic screenshots are in `docs/assets/liquid/aurora-dashboard/`. The command-palette browser journey covers both shortcuts and the create form, including mobile width and accessibility. Continue with large-list keyboard and touch acceptance and compact error states. Verify the pushed checkpoint in exact-SHA hosted CI.

Shell push run `51293755159` passed, while PR run `51293765448` exposed an axe contrast failure in the active sidebar link during theme switching (4.41:1). The follow-up removes foreground/background interpolation from navigation links. It also bounds the existing asynchronous review-detail unit wait without relaxing the retry, version, or consent assertions. The full frontend unit suite passed 11/11. The affected native workspace browser regression passed, including its dark-theme axe check. Hosted checks remain the exact-SHA gate for this correction.

## Aurora shell checkpoint (2026-12-23)

The feature branch began clean at `89d3e58d0d819ea10133f6cd9395eaea62721bfd`, matching the fetched remote. The new [Aurora brief](AURORA_DESIGN_BRIEF.md) records sampled visual priorities. This checkpoint refines navigation grouping, compact accessible names, readable navigation type, semantic shell tokens, and dashboard link theme transitions. The completed onboarding and actual-data dashboard remain intact. The production build, 11 frontend unit tests, and command-palette Chromium workflow passed. Six rendered overview states passed width and scoped axe checks, with screenshots reviewed. See the latest [frontend audit](PREMIUM_FRONTEND_AUDIT.md) and [performance note](FRONTEND_PERFORMANCE.md). Continue with dashboard journey shortcuts and large-list keyboard/touch acceptance. Preserve the backend scope and draft PR; main is untouched.

Use `/workspace/ai-dev-collab-platform`, branch `feature/devcollab-initial-platform`. Preserve commits and uncommitted edits. Read AGENTS.md, this file, FEATURE_MATRIX.md, SPEC_AUDIT.md and the latest DEVELOPMENT_PROGRESS.md entry. Read only relevant SPEC sections; section55 defines priority. Do not restart working features.

## Immediate priority: DevCollab Liquid frontend

The uploaded LIQUID_GLASS_BRIEF.md supersedes prior visual instructions. Frontend transformation now takes priority over the backend notification/indexing backlog. Read UI_UX_AUDIT.md, DESIGN_SYSTEM.md and UI_UX_PROGRESS.md before continuing. Preserve all working APIs, permissions, assistant idempotency/streaming and data. Foundations/shell checkpoint4ba45de has green Actions48763560115. Public landing/authentication checkpoint has ten frontend tests/build, all15 Docker workflows and38 sampled public/theme/width captures without detected axe/overflow/broken-resource failures. Guided onboarding and actual-data dashboard are implemented on this feature branch; see the 2026-12-16 progress entries for evidence and test limits. Lighthouse mobile lab sample97/100/96 (performance/accessibility/best practices), not field data. Next implement dedicated task workspaces, then continue broader visual/accessibility acceptance. The full redesign is not complete.


## Backend continuity baseline

Latest pushed implementation: **e73405d** (migration130, monotonic channel read state and current-permission revalidation). Local verification: **91 backend tests**, Ruff/mypy22 modules, **ten frontend tests**, production build, **all14 rebuilt Docker Chromium workflows**, actual PostgreSQL grant/revoke/read-cursor/workspace-removal races. Remote run **48753220221** is fully green across backend/frontend/integration, including service races, isolated restore, the14-workflow browser step and monitoring. The following documentation-only commit records this result; e73405d is the verified implementation SHA.

Preceding **38a5249** is fully green in Actions48752164118; **c0532b2** in48750541903; recovered assistant/privacy **1efb905** in48732800786. Earlier de3a3fb/31a364d/f9ce5b5/5f60166 history is preserved. Baseline83 tests were independently rerun after recovery before extending to91. No paid AI calls. Main is unchanged. Draft PR: https://github.com/sweetsantu05/ai-dev-collab-platform/pull/1 (never merge automatically).

Already implemented: durable assistant idempotency and fenced progressive streaming; cancel/retry/interruption recovery; private saved requests; renewed external-processing consent; request erasure/tombstones; private channel grants across REST/socket/search/activity/inbox; permission-lock revalidation; persistent per-user read watermarks. Do not regenerate these features. Legacy `/intel/ask` retains its older non-keyed contract.

## Runtime and checks

This replacement machine initially contained only the initial checkout and no uncommitted edits. The development branch was recovered by fetch/switch, without resetting history. Old environment logs/volumes were not available. The **current fresh** `devcollab-acceptance` stack is healthy on localhost18080 through migration130, using synthetic mail and deterministic embeddings. Preserve its volumes. Native8010/5174 are not running. Cloud ports8000–8002/8080 are reserved.

- Backend cwd `backend`: `.venv/bin/ruff check app tests migrations`; `.venv/bin/mypy app --ignore-missing-imports`; `.venv/bin/pytest -q`. Dependencies: `UV_CACHE_DIR=/tmp/devcollab-uv-cache UV_PYTHON_INSTALL_DIR=/tmp/devcollab-python uv sync --frozen`.
- Frontend cwd `frontend`: `npm test`; `npm run build`. Install with `npm_config_cache=/tmp/devcollab-npm-cache npm ci` if needed.
- Root build: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/cloud-build.yaml -f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml build migrate frontend`. Use `set -e` before dependent start/test commands. Keep proxy/TLS trust; BuildKit mounts the configured CA as a secret.
- Root start: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/embedding-test.yaml -f infrastructure/test-mail.yaml up -d --wait`.
- Frontend browser: `TEST_MAIL_CAPTURE_DOCKER=1 TEST_COMPOSE_PROJECT=devcollab-acceptance TEST_VECTORS=1 E2E_BASE_URL=http://localhost:18080 CHROMIUM_PATH=/usr/bin/chromium npx --no-install playwright test --workers=2`.
- Registration is intentionally15 per5min per peer; the full15-browser suite uses15 users (the public test registers none). Wait for a fresh bucket or use a fresh isolated stack before repeating; never weaken throttles. Backend service smoke registrations are a different peer.
- Root PostgreSQL smoke: `WEB_PORT=18080 docker compose -p devcollab-acceptance exec -T backend python - < scripts/verify_private_channels.py`. It tests actual blocked writers via pg_blocking_pids, not timing guesses. Other service/restore checks are listed in `.github/workflows/checks.yml`.
- Replacement checkout file modes required755 on infrastructure/postgres and644 on its nonsecret SQL/Nginx config for container readers. Secrets/.env remain private. No blanket permission change.
- Latest logs: `/tmp/devcollab-cursors-backend.log` (91 passed,56.96s), `/tmp/devcollab-cursors-all-browser.log` (14 passed,45.8s). Historical85% coverage is not a current coverage measurement. Raw Actions log downloads get managed403; use job/step metadata without bypassing policy.

## Backend backlog — resume after the visual transformation

1. Implementation e73405d is fully verified in Actions48753220221. Check git status/recent history and preserve any newer edits. Commit/push continuation documentation if still uncommitted. Preserve draft PR and main, then continue the next functional milestone below.
2. Audit remaining P0 permission/reconnect/failure acceptance without repeating proven cases. Pool exhaustion, broad role/browser edges, migration-failure and representative packet-loss/load acceptance remain partial. Controlled transport loss, lease expiry and actual review-worker SIGKILL recovery are already tested.
3. Implement remaining notification events/navigation (SPEC18). `work.event` currently notifies an assignee; subscriptions/reporters, invitation delivery before workspace membership, repo/sprint events and complete destination links need explicit design/tests. Do not expose private-channel events through broader feeds.
4. Implement durable asynchronous repository indexing (SPEC23/34); current bounded snapshot indexing is synchronous. Add job progress/cancel/retry/fencing with fixture-based tests and real UI before marking it verified.
5. Continue retention/performance budgets, analytics/exports, assistant code highlighting/copy, accessibility/UI, production rehearsal and remaining learning/interview material in audit priority order. All25 milestone-group statuses are conservative; sentence-level reconciliation and release acceptance remain unfinished.

## Security and operational caveats

Never purchase services, make paid calls, expose credentials/mail content, execute submitted/retrieved code, delete original data/volumes or bypass managed networking. Real provider quality, external email/OAuth and live private GitHub acceptance are not proven. Local managed Grafana datasource previously got upstream403; fresh local monitoring has not been revalidated here, while prior remote integration monitoring is green. Production TLS/off-host/PITR/RPO/RTO and representative capacity remain unverified.

Private channels require explicit grants even for administrators. Creator and already-granted owner/admin manage access; creator self-removal is refused, orphan-manager recovery/transfer is incomplete. Migration120 refuses privacy-destructive downgrade while private channels exist. Read cursors acknowledge only explicit displayed-message actions, exclude own/deleted messages and refresh across devices within30 seconds; no large-channel performance claim.

## Latest visual work checkpoint (2026-12-16)

The onboarding/dashboard milestone is complete. The first project workspace slice is now implemented and locally verified on the feature branch: actual-data project overview, project list status/search/layout controls, URL-backed project views and an accessible issue detail drawer with comments/activity. Browser checks include mobile 390px overflow and axe on the project overview/drawer. Screenshots are under `docs/assets/liquid/projects/`.

Collaboration E2E timeout diagnosis: the failure was a cold WebSocket reconnect after reloading the recipient into the public `#engineering` channel following private access revocation. The test's 5-second status wait was too short on loaded workers; the final screenshot showed the public channel connected after it expired. That wait is now15 seconds; all security/access assertions and retries=0 are unchanged. The test passes locally in55.9s. The test-specific timeout ceiling is90 seconds; suite-wide default remains60 seconds.

Verified locally after this slice: frontend unit suite (5 files/10 tests), production build, Docker Chromium workspace flow, sprint planning/completion flow and focused collaboration flow. Next: finish project issue filtering/edge cases, redesign the Kanban board, then improve sprint planning/management. Continue updating this file and `docs/UI_UX_PROGRESS.md` at each verified checkpoint. Main remains untouched.

### Latest verified checkpoint (2026-12-16)

The Kanban/sprint slice is implemented following pushed checkpoint `41eeb8ee7c8a40d0cc03040be36885fe3133cbea` and included in the latest feature branch checkpoint. Kanban counts now come from a tenant-authorized filter-aware backend endpoint; drag, keyboard status/reorder and persisted order are retained. Sprint planning shows real backlog/sprint issues and supports versioned assignment; invalid date ordering is blocked and completion behavior is explicit. Axe found/fixed a sticky breadcrumb contrast issue.

Verification after the changes: backend92 passed, Ruff/mypy pass, frontend10 tests/build pass, Docker workspace and sprint E2E2 pass. Browser checks include matching lane counts under filters, drag/reload persistence, dark/light axe checks, 390px overflow, issue drawer focus return, date ordering, sprint assignment/progress/completion. Collaboration timing fix remains green from the preceding checkpoint. Screenshot evidence is in `docs/assets/liquid/projects/`. After committing/pushing this checkpoint, continue with remaining project issue management edge cases and all-theme/viewport acceptance; do not mark the full redesign complete. Main remains untouched.

### Pushed issue-detail milestone

Issue-detail authoring and dependency links were pushed as `8c907e2` to `feature/devcollab-initial-platform`. The drawer now has safe Markdown preview, project-scoped dependency navigation/add/remove, clearer stale error cleanup and resilient focus restoration. Existing backend permission, same-project, duplicate and cycle protections remain unchanged. Docker Chromium verifies preview sanitization, saves, dependency add/remove and cycle denial; axe/390px checks pass. Screenshots are under `docs/assets/liquid/projects/`.

### Current visual workspace checkpoint

The assistant/code-block workspace is pushed as `0c60dc5`, the AI code review workspace as `491e09e`, and repository intelligence as `6f5e085`. The current collaboration route polish separates channels, live thread, composer, inbox and activity while retaining existing API and private-channel behavior.

Verified locally: frontend suite (5 files/11 tests), production build, and Docker Chromium two-browser workflow. The full workflow covers messages, notifications, offline catch-up, private access, read persistence and session revoke. Axe passes at desktop light and mobile dark; the 390px composer clears the mobile dock. Screenshots are under `docs/assets/liquid/collaboration/`. Remote Actions for `6f5e085` passed backend/frontend but failed the integration browser step. The metadata does not identify the test, and managed log access is blocked. Local focused collaboration passed in21.4s with all assertions/security and zero retries unchanged.

The knowledge workspace was committed and pushed as `a875cc2`; its captures are under `docs/assets/liquid/knowledge/`. The onboarding repository pin was updated to that full pushed SHA and saved in the environment draft for review/publication. The notification center and preferences milestone is implemented and verified locally; its code/docs/screenshots are pending a commit/push.

Remote Actions show two attempts for `97c5c5a`: the first failed backend pytest and skipped integration; the follow-up passed backend/frontend but failed the integration browser regression step. Job metadata does not expose the failing browser test, and managed logs are inaccessible. Do not loosen assertions, retries or security controls. Focused local collaboration and knowledge journeys pass.

See the latest notification center entries in `docs/DEVELOPMENT_PROGRESS.md` and `docs/UI_UX_PROGRESS.md`. Contextual links are currently provided for existing message notification events only; keep the existing permission predicate authoritative. Next continue comprehensive route/theme/viewport/accessibility/performance acceptance and remaining feature backlog. Keep `main` untouched and preserve guided onboarding/dashboard. Full Liquid Glass redesign remains incomplete.

### Settings milestone checkpoint (2026-12-16)

Account/profile and workspace settings polish is implemented locally after pushed notification checkpoint `acadefcf`. The account browser workflow passes profile editing, password change, session revocation and recovery navigation. The workspace browser workflow passes existing onboarding/project/review paths, active workspace rename, axe at desktop-light/mobile-dark and 390px overflow. Frontend unit tests/build pass. Reviewed captures are in `docs/assets/liquid/settings/`. The workspace rename uses the existing backend endpoint with owner/admin role gating; existing workspace creation/invitation and account security behavior remain.

A review status badge contrast issue was found during the broader journey and corrected without changing test assertions. Next: commit/push this milestone, update the environment draft pin, then continue full route/theme/viewport acceptance and the remaining feature backlog. The notification checkpoint Actions status should be checked; earlier browser integration failures are only reported at generic step level because managed test logs are unavailable. Local focused workflows pass; preserve assertions, retry count and security controls. Main remains untouched and the complete redesign is not finished.

### Cross-route acceptance checkpoint (2026-12-16)

After `1b020ef`, corrected the collaboration disabled read-action contrast and fixed the pagination E2E navigation/expectations: project pages open at Overview, counts report the total set, and the list renders 50 then 4 rows. Focused collaboration (23.3s) and pagination (2.8s) workflows pass. Frontend 5-file/11-test suite and production build pass. The full 15-test browser run passed 13 tests; repository test registration returned 429 after prior suite runs exhausted the existing 15/5-minute limit, and the following review route timed out because setup could not authenticate. A fresh isolated Compose stack was attempted but failed to create a backend container due no space left on device; only that new stack and its empty volumes were removed. No rate limits, retries, assertions or security controls were weakened. Continue browser acceptance when resources permit. Current feature branch includes these uncommitted acceptance fixes; main is untouched.

### Latest pushed checkpoint (2026-12-16)

Feature branch now includes account/workspace settings at `1b020ef` and cross-route acceptance fixes at `e6ab119f7519471be23c5478aaf9cb3bb0312fa5`. The latter fixes dark-theme contrast on disabled collaboration read actions and corrects pagination test navigation and dataset expectations while adding explicit 50/4 page-row assertions. Both commits are pushed; `main` is unchanged. The onboarding environment repository pin is saved to `e6ab119f7519471be23c5478aaf9cb3bb0312fa5` and awaits user review/publication.

Frontend unit tests (5 files/11 tests), production build, focused collaboration E2E and pagination E2E pass. The broader 15-test run passed 13; later repository/review cases hit the existing registration cap following earlier local runs. A fresh isolated Compose run was blocked by the exhausted container filesystem; its newly created empty stack resources were removed. Hosted checks for the settings checkpoint show backend/frontend success and integration browser step failure, with no test-level identity exposed; managed log retrieval returned 403. Do not bypass log access, weaken assertions or relax registration limits. Continue with a full browser run when a clean registration bucket and sufficient disk space are available, then address any actionable failures and continue the remaining responsive/theme/accessibility acceptance. Full redesign remains incomplete.

### Release integration diagnosis after 776d2af

Actions run 49797717270 passed backend and frontend. Its integration check annotations identify a single landing-page axe failure during the theme change. Read the structured diagnosis with `gh api repos/sweetsantu05/ai-dev-collab-platform/check-runs/153422138923/annotations`. The shared button background transition was removed to apply foreground and background together. This hosted failure differs from local registration throttling.

The healthy existing `devcollab-acceptance` stack at port 18080 passed all 15 Playwright tests at the baseline after the registration window cleared. The rebuilt landing case passed with both themes and ten widths. Backend 92 / frontend 11 tests, Ruff, mypy and production build passed. Current preflight showed 2.2 GB free and 51% inode usage before rebuilding. Reuse the existing stack and allow the five-minute registration bucket to clear before a full rerun. Confirm new Actions results for the pushed source, then continue route acceptance and My Work. Remaining release phases are open.

### My Work after f3defe5

The theme correction is pushed as `f3defe5db749c4632fa7036379f593546d2ba0a7` (Actions push run 49851701464). The next feature checkpoint implements the section 29 My Work page. Its API is scoped to the current workspace and assignee, with bounded due-date-ordered pagination and archived item exclusions. Verified the new API regression and the expanded pagination/My Work Chromium case against FastAPI, Vite and a fresh migrated SQLite database. Screenshots in `assets/liquid/my-work/` cover 1440 px light and 320 px dark. Hosted integration must verify this checkpoint against PostgreSQL. The existing synthetic Compose stack remains available for service/browser verification after the registration bucket clears. Continue route acceptance and the notification recipient/destination audit. The larger notification, indexing, analytics and production milestones remain incomplete.

### Review notifications after My Work

Theme checkpoint `f3defe5db749c4632fa7036379f593546d2ba0a7` passed all 15 Docker Chromium workflows locally and passed backend, frontend and integration in Actions run 49851701464. My Work and the refreshed Windows guide were pushed as `9cda68dc7d4e8bc35aafc1a0555ddab58b6a519f` (run 49852901363). The next checkpoint adds matched review links and broker/recovery failure notices, covered by 18 focused backend cases and a browser test that opens the completed review through the notification center. The private-channel boundary and registration cap remain unchanged. Next extend assignment, comment and status recipient rules with persistent subscription support and permission-checked issue destinations, then cover invitations, sprints and repositories. Continue cross-route acceptance and check the new commit's hosted integration status.

The review notification source is pushed at `543254396fe96a49480f45e8f80ad2890bc7c1ca` (push run 49853685322, PR run 49853708500). The branch's browser and performance sample is recorded in [release acceptance evidence](testing/RELEASE_ACCEPTANCE.md). Local Playwright 15/15 full regression applies to `f3defe5` on Compose. The My Work and review-destination workflows were verified separately on the newest code with a migrated native SQLite database. Before merge, confirm the actual release commit's hosted PostgreSQL, worker, browser and monitoring integration results.

The push run for `5432543` passed backend/frontend, service workflows and backup restore, then passed 14 of 15 browser cases. A GitHub check annotation identifies notification helper contrast at collaboration line 59 during popover entry. The PR run for that same source passed all jobs. The follow-up fixes the opening fade and adds an opacity assertion before the unchanged axe and reconnect/access assertions. Local Compose Chromium collaboration and landing passed 2/2 on the corrected production frontend. Verify the follow-up SHA in both hosted runs. The remaining issue notification slice should start with assignment recipient changes and authorized issue destinations.

### Functional checkpoint after 2b192fb

Baseline push 49855638305 and PR 49855658070 passed all jobs. Work notifications now cover assignments, comments, mentions and subscribed status changes. Sprint and repository synchronization notices and verified pending invitations are available in the notification center. Migration `140_issue_subscriptions` stores subscriptions and cascades them on membership deletion. Contextual links revalidate the target in the current workspace, while channel links still use the existing private-grant predicate. See DEVELOPMENT_PROGRESS.md for recipient rules and test evidence. Next extend repository snapshots with a durable queue, worker fencing and crash reconciliation while keeping the valid snapshot intact until publication.

### Repository indexing after 4fabed0

Work notification checkpoint is pushed at `4fabed02e2433f237c3e6818f248fa502e760ae3` (push 49860011709, PR 49860029120). Migration `150_repository_index_jobs` adds an idempotent durable queue. The repository UI uses it, while the bounded synchronous compatibility endpoint remains available when no queued job conflicts. Local tests and the real PostgreSQL/RabbitMQ/Celery crash recovery fixture passed. Run `scripts/verify_index_worker_recovery.py` from the backend directory with its virtualenv on PATH and explicitly isolated development/test service settings. It provisions a random disposable database and queue and terminates only its own worker. Browser tests use the synthetic repository. Live external repositories and large incremental indexing remain unverified. Next implement bounded date-filtered engineering analytics and authorization-checked reporting.

### Analytics and exports after f21470f

Repository queue source is pushed at `f21470f5c5b26e7150aaf373f1e1ae0a8abad27b`. Its push run 49861370768 was green including hosted Chromium, PostgreSQL and RabbitMQ/Celery. Its PR run 49861389454 exposed a sprint test race: the submit button name disappeared while the PATCH was still pending. The test now waits for the successful response before asserting committed fields. The notification checkpoint's knowledge revision race is also fixed, with a deterministic response gate in the browser regression.

Engineering analytics and manager exports are available from **Analytics**. See [definitions and limits](ENGINEERING_ANALYTICS.md). Next add reliable historical issue-cycle and finding-resolution events, administrative audit/retention views, and the complete idempotent synthetic demo. Continue the specification audit and final acceptance with exact-SHA CI.

### Administration after dde9190

Analytics and report exports are pushed at `dde9190f656184840a3ae60575146a2469ab5bc5`. The workspace audit and job diagnostics use manager authorization and the existing private-channel visibility predicate. Membership and invitation audit entries are excluded from general activity. Local 104 backend tests, frontend tests/build and three focused Chromium workflows passed. Automated retention and broader administrative audit history remain open.

### Synthetic demo after 61f0b41

Audit checkpoint `61f0b41bfa96fd7639f16ca9f71ec64d67784f75` adds manager-only audit events and queue/review diagnostics. The next checkpoint adds [repeatable synthetic seeding](DEMO_WALKTHROUGH.md) and [release workflow learning diagrams](learning/RELEASE_WORKFLOWS.md). Repeated seeding passed against the real local app without duplicate fixture records. Continue historical metrics, retention, remaining links and integration boundaries before production acceptance. Check the exact final SHA in both hosted runs, and preserve the draft PR and main.

### Interrupted-session recovery

The demo seed and presentation changes survived in the workspace and are now included in the recovery checkpoint. The interrupted isolated PostgreSQL vector browser run completed successfully, as recorded by Playwright's persisted result and the API log for vector search and the assistant citation workflow. This was deterministic test retrieval. Audit source `61f0b41bfa96fd7639f16ca9f71ec64d67784f75` passed both hosted runs (49864044910 and 49864059037). The native run passed 14 workflows, with the vector case intentionally disabled there. Next implement bounded retention without removing replay or request identity records.

### Retention and PostgreSQL follow-up after dfe112b

Recovered demo checkpoint `dfe112bf27408f598ddf4c0132600e0ce734bf9a` is safely pushed. The additional [demo captures](DEMO_WALKTHROUGH.md) are synthetic. The real pgvector follow-up now covers replacement, stale vectors, branch citations and mismatched-connection rejection in the existing worker integration smoke. The new [retention policy](deployment/RETENTION.md) runs via beat and keeps active/revoked-session replay data until expiration plus grace. Assistant processing payload cleanup defaults off. Next implement historical issue cycles, finding transitions and sprint completion snapshots without deriving synthetic history from current status.

### Recorded engineering history after cfb2854

Retention/vector/demo evidence is pushed at `cfb285495938a68a37838ba0749b24c3c727a28c`. Migration `160_engineering_history` adds transactional lifecycle facts for issue states, finding changes and sprint closure. PostgreSQL verified the migration, reopening, UTC grouping and the sprint snapshot before backlog return. See [analytics definitions](ENGINEERING_ANALYTICS.md). Next add the issue parent/subtask workflow to the existing versioned issue editor and reconcile the remaining SPEC acceptance gaps.

### Project work after 42a96bc

Transactional history checkpoint `42a96bc1ccabdb9aee8e65781fbe077de74b31c2` passed both hosted runs (50246781212 and 50246787483). The following checkpoint adds the versioned hierarchy UI, scoped project knowledge, and a CI backend coverage report. Local Chromium workspace fixtures passed the hierarchy and project-library journeys. Next examine repository-to-project and issue-to-commit/PR associations, keeping fixture and real-provider acceptance distinct.

### Issue repository references

Hierarchy and project knowledge are pushed at `7ea18cfdd764c78097aad9068ef46da8c9c0fc21`. Migration `170_issue_repository_references` adds validated issue links to connected commits and pull requests. The project overview derives its repository list from active issues. Use the repository Chromium regression and `backend/tests/test_work_references.py` to check attachment, scope and disconnect cleanup. Continue with repository pagination and provider backoff, then private-channel manager recovery and remaining role-based acceptance. Record external-provider and deployment verification separately from synthetic runs.

### Bounded GitHub reads

Repository reference checkpoint `206ac9bf9435d1f65a2cf8c7f4aa9594b11e27c6` is pushed. GitHub snapshots now use capped pagination, retry one transient read, and return `Retry-After` on throttles. Failed synchronization preserves the previous snapshot. The repo card reports sync time and preview limits. Recheck with `backend/tests/test_github_integration.py` and the synthetic repository Chromium flow. Continue with private-channel manager recovery, direct project repository associations, and real-provider acceptance when authorized credentials are available.

### Acceptance follow-up

GitHub reliability checkpoint `ad3ed13facee4d1ae792f118ada90e716643d5d2` is pushed. The follow-up keeps the knowledge editor open after saving an existing document, gives the full workspace browser journey time for its existing checks, and tests both sides of the login rate-limit window with a controlled clock. Run the full frontend Chromium suite and backend coverage checks, then consult the exact head SHA in the draft PR before release. The native SQLite run excludes pgvector. The Docker integration workflow runs the separate pgvector browser case with deterministic embeddings.

### Private-channel manager recovery

At `fc2fbc9`, both hosted checks passed (50257101169 and 50257109783). Migration 180 records the designated channel manager on their explicit grant. Workspace removal deletes the grant and downgrading to viewer clears its management designation. A current write-capable grantee can recover an otherwise unmanaged channel without changing the set of readers. An authorized manager can transfer management to an existing write-capable grantee. A channel with no eligible granted member stays sealed. Channel audit events follow the existing current-grant filter. Next, implement direct project repository associations from SPEC §14.

### Direct project repositories

Private-channel recovery is pushed at `1c978d34e1e98e1fcdd9fdc3b1cabb52014eaba6`. Migration 190 adds direct associations to workspace repositories. Run `backend/tests/test_work_references.py` and the repository Chromium workflow for cross-workspace denial, viewer and archived-project permissions, independent issue links and disconnect cleanup. Project knowledge stays scoped by its existing project filter. Continue with migration-failure and resource-exhaustion acceptance, then review project-scoped assistant context.

### Database readiness and release rehearsal

Direct project repositories are pushed at `3082abc222aeb823a55c3f899cbf7c1da07852b5`. Readiness now validates the applied Alembic revision and a core table. PostgreSQL checkout exhaustion is a sanitized 503. The new CI fixture verifies failed migrations, pool saturation and temporary database refusal using a database it creates. The seed was run twice and the stable record counts and 120-issue timing sample are documented in [release acceptance](testing/RELEASE_ACCEPTANCE.md). The next open functional task is project-scoped assistant context. Preserve current authorization, request idempotency, consent and citations when adding a scope.

### Premium frontend refinement

Release checkpoint `8245b01fd8ab3dd65520b059331f145ac14a853c` passed hosted push 51119348380 and PR 51119365130, including Docker integration. The next frontend checkpoint improves workspace loading, landmark focus and tablet dashboard layout. Settings now load in a route bundle. Continue with keyboard and touch acceptance for large project and repository lists, then review compact empty and error states. Project-scoped assistant retrieval remains an independent functional gap. [Premium frontend audit](PREMIUM_FRONTEND_AUDIT.md)

The shell and tablet checkpoint is pushed at `5f9401f53efbd31d828f0a1f08944f6baa84c99b`. The follow-up preserves the streaming regression's durable-request assertions while synchronizing on the rendered terminal conversation. The audit now includes 414 width checks. Verify the exact latest commit in the draft PR.
