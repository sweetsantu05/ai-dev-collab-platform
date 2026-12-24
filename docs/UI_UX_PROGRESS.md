# DevCollab Liquid progress

### Kanban theme transition contrast

The board's lane background now switches with the theme in the same frame as its text. The previous 220 ms lane background transition produced a measured 3.24:1 intermediate contrast in hosted Chromium. Border and shadow feedback remain. The affected workspace browser journey passed twice locally with its dark-theme axe check.

### Private conversation revocation recovery

When a selected private conversation is revoked, the channel list and live socket may update in either order. The collaboration view now retains a generic “Session expired or access revoked” state for an explicitly selected missing channel instead of silently switching the thread to a public channel. Its name and messages are absent. The focused two-browser workflow checks the stored revocation, denied REST access, live status, stale deep link and existing notification behavior. No private-channel permission changes were made.

Both the socket closure and missing-channel paths use one padded unavailable state with a heading and a link-free direction to choose another visible channel. The [390 px dark capture](assets/liquid/premium-v2-after/private-channel-unavailable-dark-390.png) passed full-page axe and width checks.

### Premium frontend v2 issue editor hierarchy

The issue drawer now places status and priority side by side near the description, with the remaining planning fields in a separate named group. This shortens the common editing path on a 390 px screen without hiding optional controls. At 320 px the optional fields use one column. [Three edited drawer captures](assets/liquid/premium-v2-after/) were inspected; all passed axe and horizontal-width checks. Existing issue save, dependency navigation and drawer focus return passed in the workspace browser journey. Keyboard focus on the emulated-touch board's status control clears the mobile dock.

### Premium frontend v2 tablet rail

At 768 px the expanded rail narrows to 188 px, leaving a 529 px main area in the rendered project fixture. The rail reaches 220 px by 1024 px; compact mode and the under-768 px mobile dock retain their behavior. [Four tablet captures](assets/liquid/premium-v2-after/) were inspected in both themes. Full-page axe, page width and navigation-label clipping checks passed; the command-palette journey still passes its keyboard, tenant-switching and compact preference assertions.

### Premium frontend v2 disabled controls

The shared disabled button now uses theme tokens for a readable label and surface. In the repository view, a capability-specific explanation sits beside the disabled embedding action and supplies its accessible description. The synthetic repository browser flow and both theme axe checks pass. Full light desktop and dark 390 px captures are in `assets/liquid/premium-v2-after/`. Enabled state, consent and backend rules remain unchanged.

### Aurora compact issue filters (2026-12-23)

At 760px and below, issue search stays visible while the advanced filters can be expanded from a named button with `aria-expanded` and an active-filter count. Existing server queries and desktop controls remain in use. The 54-issue pagination journey confirmed an urgent priority selection persists through collapse, expansion and desktop resizing. [Light collapsed](assets/liquid/aurora-filters/collapsed-light-390.png), [light expanded](assets/liquid/aurora-filters/expanded-light-390.png), and [dark collapsed](assets/liquid/aurora-filters/collapsed-dark-390.png) 390px captures were reviewed; the two light states had zero scoped axe violations and no page overflow. Full filter-combination and physical-device acceptance remains open.

### Aurora emulated-touch board acceptance (2026-12-23)

An additional 390px Chromium context with `hasTouch` exercised the existing board status selector as the touch alternative to drag. The move persisted after reload, tapping the card opened the issue drawer, and the API still reported the moved status. A separate light-theme touch capture exposed high-priority pill contrast at 4.44:1; the light warning token now produces a calculated ratio above 5:1 on the mixed pill surface. The [final mobile board](assets/liquid/aurora-touch/board-after-touch-390.png) was reviewed and had no horizontal page overflow or scoped axe violations. Physical touch and gesture drag remain unverified.

### Aurora repository recovery (2026-12-23)

A repository deep link can now return to the full connected list with keyboard focus restored to the visible directory label. A stale link presents a generic unavailable state with Retry and the same return path. The full synthetic repository browser journey passed after adding valid-link and post-disconnect checks. The [light desktop linked repository](assets/liquid/aurora-repositories/deep-link-light-1440.png) and [dark mobile unavailable state](assets/liquid/aurora-repositories/unavailable-dark-390.png) were reviewed. The 390px error state had no page overflow or scoped axe violations. This is browser pointer/keyboard testing; physical touch remains open.

### Aurora dashboard journeys (2026-12-23)

The overview's primary action opens the real project creation form in one selection for roles allowed by the existing project UI. A viewer sees Open projects. The assigned metric now opens the current user's real My Work list in one selection. The project form is URL-driven and starts focus in Project name. Closing or saving clears the query. An actual synthetic owner, project and assigned issue were used for [desktop overview](assets/liquid/aurora-dashboard/overview-light-1440.png), [mobile overview](assets/liquid/aurora-dashboard/overview-dark-390.png), and [mobile form](assets/liquid/aurora-dashboard/create-project-dark-390.png) captures. The prior path from overview to project form required opening Projects, then selecting New project; the new path takes one selection. The prior path from the metric to My Work required a separate navigation link; the metric now opens it directly.

### Aurora shell foundation (2026-12-23)

Reviewed the existing baseline overview and the running synthetic overview. Reorganized only existing navigation destinations, increased rail type size, gave compact links explicit accessible names, and added a secondary active rail and focus token. The completed onboarding and dashboard data panels remain. The dashboard secondary-action surface no longer animates separately from its foreground during a theme switch. Six overview screenshots at 390, 768, and 1440px in light and dark themes are in `assets/liquid/aurora/`. The design direction and remaining priorities are in [AURORA_DESIGN_BRIEF.md](AURORA_DESIGN_BRIEF.md).

Baseline: cbfd33d (implementation e73405d). Work branch feature/devcollab-initial-platform; draft PR#1. The prior backend/assistant/private-channel/read-state functionality must remain intact. Original product requirements remain in SPEC.md; the current visual brief is LIQUID_GLASS_BRIEF.md.

## Verified foundation milestone

Latest verified local/pushed foundation implementation:4ba45de, based on cbfd33d. Remote Actions48763560115 is confirmed fully green. The following public-page checkpoint extends this foundation; preserve later uncommitted work on interruption.

Completed locally: visual audit; semantic light/dark/material/motion tokens; bundled licensed fonts; original mark/favicon/loader; preference bootstrap/provider; reduced transparency/motion; grouped floating desktop shell and persistent compact preference; native mobile dialog/dock; real notification popover/filters/read actions; profile menu; corrected board/channel landmarks; stable streaming controls; session-ended recovery feedback. Original APIs, consent and durable request identities are preserved.

Evidence:28 before screenshots,34 after route/theme/width captures, six shell interaction states and three reviewed component baselines. Latest34 captures: zero axe findings, zero page overflow, zero uncaught page errors. All nine requested widths checked on overview; this is not all-page responsive or WCAG certification. Real Chromium156 component baseline comparisons pass. Full91 backend tests(53.65s), ten frontend tests, production build and all14 Docker browser workflows(51.1s) pass.

Regression fixes: corrected hidden drawer selector duplication, light badge contrast,320px toolbar crowding and accessible input boundary contrast. Moved generation controls above a bounded answer and made them sticky; unique streaming fixtures prevent retrieval deduplication collapsing the cancellation window. Global session expiry can legitimately precede socket policy feedback; UI now explains session termination and the browser test also proves revoked API access. No provider timing or security policy was weakened. Initial missing snapshot baselines were reviewed, then compared successfully without blind updates.

Local diagnostics: overview LCP444ms/CLS0.02336, projects LCP536ms/CLS0.02334; one1440x900 headless Chromium156 sample per route on localhost/shared Cloud, no throttling. Raw conditions/results: assets/liquid/performance/shell-local.json. These are not Lighthouse, INP, field CWV,60fps or capacity claims. Current main JS116.06kB gzip, deferred knowledge54.52kB, CSS9.32kB (Vite reports kB; exact bytes in build output). Broader measured acceptance remains pending.

Authenticated checks use the real Docker frontend18080. Vite5174 is correctly rejected by the configured CSRF Origin policy; do not bypass it. A full regression was scheduled in the next existing registration window rather than resetting counters. No paid AI calls or data deletion.

Guided onboarding and the actual-data dashboard are complete. The first dedicated project workspace slice is implemented on this feature branch: project overview/list filtering and URL-addressable accessible issue drawers. Next expand project issue workflows, then Kanban and sprint planning/management. Commit/push each verified milestone before expanding scope.

## Remaining visual milestones

Guided onboarding; enriched actual-data dashboard; project/list/issue drawer; board/sprints; dedicated assistant/history/context/code controls; review split panes; repository/file workspace; knowledge editing/revisions; messaging/navigation; notification destinations/settings; all-screen light/dark/mobile/accessibility and measured performance. Do not substitute styled mock UI for real APIs or invent pending backend capabilities.

Required final report/acceptance remains unfinished. Reduced-transparency, focus, keyboard, all nine widths, every page/state and real performance must be verified. No complete-redesign claim.

## Local commands

- Existing preserved Docker stack: localhost18080, project devcollab-acceptance, synthetic mail/demo embeddings, migration130.
- Rebuild frontend on the trusted origin: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/cloud-build.yaml build frontend`, then start frontend with the normal embedding-test/test-mail overlay and `up -d --no-deps --wait frontend`. Vite5174 is for public/static work only unless a separately configured isolated backend explicitly trusts it.
- Audit: `E2E_BASE_URL=http://localhost:18080 node frontend/scripts/visual-audit.mjs after` (root). Before phase seeds only synthetic API records; do not rerun it against production. Session/fixture state lives only in /tmp and may need recreation after environment replacement.
- Frontend: npm test; npm run build. Keep all14 existing browser workflows. Extend an existing fixture for shell interactions to avoid exceeding legitimate registration throttles.
- Apple URLs: all four requests blocked by managed403. Do not bypass policy or claim they were read. GitHub maps checked e73405d author/committer to sweetsantu05; preserve author history and never auto-merge main.

Visual comparison command (frontend cwd): `VISUAL_REGRESSION=1 TEST_MAIL_CAPTURE_DOCKER=1 TEST_COMPOSE_PROJECT=devcollab-acceptance TEST_VECTORS=1 E2E_BASE_URL=http://localhost:18080 CHROMIUM_PATH=/usr/bin/chromium npx --no-install playwright test e2e/search.spec.ts --workers=1`. Baselines are pinned to the recorded Linux/Chromium156 conditions; inspect differences before changing them. Do not update baselines automatically in CI.

## Public product and authentication checkpoint

Original landing/product showcase and login/signup/verification/forgot/reset screens now use shared materials, actual captured interface previews (explicit synthetic data), native preview dialog, password visibility and accessible form state. Existing session/recovery API contracts remain intact. No fabricated customers/pricing or provider results. Public root renders while cookie refresh runs; protected routes still wait for authentication. Private page chunks are deferred and route suspension retains the workspace navigation.

Final source: ten frontend tests and production build pass; all15 Docker Chromium workflows pass(1.2m), including the14 preserved workflows and a new anonymous public test holding/releasing the actual refresh request.38 captures across both themes: landing all nine widths and five authentication/recovery routes at390/1440, zero detected axe findings/overflow/broken images/non-API resource failures. Final desktop landing and mobile dark registration inspected manually; broader assistive-technology and all-error-state acceptance remains partial.

Fixed a genuine build artifact permission defect: copied public files inherited mode600 and returned403 under unprivileged Nginx. Docker normalizes only generated dist public assets to readable/traversable; secrets are outside that context. New browser checks prove bootstrap/favicon200 and preview image decoding. Externalized tiny font assets rather than loosening CSP; corrected accessible names to contain visible labels.

Lighthouse13.8.0 mobile simulation, localhost/shared Cloud, one sample before/after: performance88→97, accessibility100→100, best-practices92→96. After FCP1058ms/LCP2664ms/CLS0.01458/TBT36ms. Root-only theme-aware image preload, public nonblocking refresh and private route splitting address late discovery. The expected anonymous refresh401 remains. No field CWV/INP, production or causal benchmark claim; exact conditions/results in assets/liquid/performance/lighthouse-public-{before,after}.json. Main JS103.85kB gzip, Landing3.46kB deferred; public/global CSS2.15/8.02kB gzip.

### Guided onboarding and dashboard (2026-12-16)

- Added optional, resumable first-run setup for project, issue, teammate invitation, clearly labeled synthetic repository, and AI studio. Each step uses existing APIs; progress is scoped to the signed-in user and workspace in browser storage, and live data also marks project, issue, and repository steps complete. Existing workspaces retain their existing route and are not forced into setup.
- Replaced the overview with actual workspace metrics, project completion, assigned issues, activity, active sprint progress, deadlines, AI review state, repositories, and unread notification count. API loading, errors, and empty states are represented directly; no sample product data is presented as live.
- Verified the full backend suite (91), `npm test` (10), `npm run build`, Ruff/mypy, focused cache tests (2), and the full guided setup plus project persistence browser workflow (1). The browser test exercises skip/resume, create project/issue, invite, fixture repo, AI studio, dashboard return, and the existing project board/review journey. Captured and reviewed desktop and390px dashboard screenshots; the mobile viewport had no horizontal overflow. These are local Chromium checks, not full route/theme accessibility acceptance.
- Updated the command-palette browser check for the new personalized dashboard title. Its axe run identified a nested complementary landmark; changed the side column to a regular content container. The command-palette, deep-link, theme, tenant-switch and axe browser workflow now passes locally (1).
- The first backend run exposed a stale cache key-count assertion; correcting that expectation restored the complete91-test pass. The initial Actions run also caught the stale heading assertion and nested landmark, both fixed in follow-up73dc91e. Actions49759441166 is green across backend, frontend and integration, including all15 browser workflows. Continue with dedicated workspaces and broader all-screen visual/accessibility acceptance; the full32-section redesign remains unfinished.

### Project overview and issue detail drawer (2026-12-16)

- Added a project overview backed by the existing project-scoped dashboard API: actual open/completed/overdue counts, status distribution, recent activity and due work. Archived projects get a clear paused-metrics state instead of misleading zero counts. Project browsing now searches name/key/description, filters status and switches between grid/list layouts.
- Added URL-addressable Overview, Board, Issues, Backlog and Sprints project views. Issue filters now include status, sprint, priority, type, assignee, label and server-supported sort modes; the list and existing persistent board-order behavior remain API-backed.
- Replaced the page takeover issue detail route with a native accessible modal drawer. It retains real issue updates, comments, activity, archive behavior, viewer/archive read-only rules, URL deep links, Escape/close handling and focus restoration. No permission or backend contract was relaxed.
- Reviewed sanitized 1440px desktop captures at `assets/liquid/projects/project-overview-light-1440.png` and `assets/liquid/projects/issue-drawer-light-1440.png`. The overview is a solid-content workspace with compact status controls; the drawer has a clear modal boundary and readable issue form. Responsive browser checks at390px report no horizontal page overflow.
- Verified frontend unit tests (5 files, 10 tests), production build, project setup/issue browser flow (1), sprint create/assign/progress/complete workflow (1), and collaboration reconnect/private access workflow (1). Axe reports zero violations on project overview and issue drawer. The collaboration test’s default 5-second post-reload status wait proved flaky: the failure capture showed the public channel and connected socket after the wait had expired. That single assertion now allows15 seconds for cold reconnect; the focused run passed in55.9s. Assertions are unchanged, retries remain zero, and the per-test ceiling is90 seconds for loaded CI workers.
- The full redesign remains incomplete. Kanban redesign, sprint planning UX, broader issue edge cases, all-theme/viewport coverage and accessibility acceptance are next. No main changes.

### Kanban and sprint planning (2026-12-16)

- Redesigned the Kanban lanes with clear hover/drop targets, collapsible states, per-lane quick create, denser issue cards with type/priority/assignee/labels, and compact responsive filters. Existing drag/drop, status select, arrow-keyboard reordering, ordering persistence, optimistic rollback and concurrent-write behavior remain in use. A browser workflow now verifies a drag from To Do to Backlog survives reload.
- Added filter-aware issue count API at `/issues/counts`, scoped through existing project membership checks and using the same text/status/type/priority/assignee/sprint/label filters as the issue list. Lane counts and result totals now reflect all matches rather than only the loaded page. Archived issues are excluded; a backend regression covers filter combinations, archive behavior and outsider denial.
- Expanded sprint planning with visible issues assigned to each sprint, actual backlog assignment and reassignment controls, date order validation, progress and estimate totals, and a clear notice that unfinished issues return to backlog at completion. Sprint assignment and completion continue through the versioned issue/sprint APIs.
- Fixed a sticky-header breadcrumb contrast finding discovered by axe on the scrolled sprint view. The affected text now uses the theme’s main text token; light/dark axe checks pass on overview, board, issue drawer and sprint planning.
- Reviewed synthetic-data captures: `assets/liquid/projects/kanban-light-1440.png`, `kanban-dark-1440.png`, `issue-drawer-light-1440.png`, `issue-drawer-dark-1440.png`, and `sprint-card-light-1440.png`. The kanban filters reflow cleanly and both themes retain readable solid work surfaces. 390px workspace and sprint views have no page-level horizontal overflow.
- Verified full backend suite (92), Ruff, mypy (22 modules), frontend unit suite (5 files/10 tests), production build, and Docker browser workspace + sprint flows (2). The sprint flow covers date validation, backlog-to-sprint assignment, progress/estimate totals and incomplete-work completion; the workspace flow covers filter counts, drag persistence, keyboard reorder and issue drawer focus return. Collaboration reconnection/access E2E remains green from the prior checkpoint. No main changes.
- Remaining work: richer issue history/editing edge cases, sprint lifecycle settings and all-theme/all-viewport acceptance. Overall redesign remains incomplete.

### Issue details: Markdown and dependency links (2026-12-16)

- Added safe Markdown descriptions with a Write/Preview toggle and readable dependency rows that open linked issues. Creation/removal uses the existing project API; server role, project, duplicate and cycle checks are preserved.
- Forms now reset transient errors when the drawer changes issues, and focus returns to the original issue button even after save-driven board refresh replaces that DOM node.
- Inspected `docs/assets/liquid/projects/issue-dependencies-dark-1440.png` and `docs/assets/liquid/projects/issue-dependencies-dark-mobile-390.png`. Docker Chromium confirms Markdown persistence/sanitization, dependency add/remove, rejected cycle, cleared stale error, Escape and focus return. Axe and page overflow checks pass with the drawer open at desktop and390px. Frontend unit suite and build pass.
- The full Liquid Glass brief remains incomplete. Continue with issue management/filter corner cases, sprint lifecycle and broader theme/viewport/accessibility review.

### AI assistant workspace (2026-12-16)

- Replaced the plain stacked assistant panel with a responsive conversation workspace: searchable history and saved-generation recovery sidebar, source-cited question/answer cards, demo-provider identification, prompt suggestions and a rounded Liquid Glass composer.
- Added an auto-growing question composer with Enter submission and Shift+Enter newline. External-processing consent and keyword/vector retrieval controls remain visible. No project/repository context picker was added because the current backend contract retrieves workspace-wide context only.
- Inspected `docs/assets/liquid/assistant/assistant-desktop-1440.png`, `assistant-mobile-390.png` and `assistant-dark-mobile-390.png`. Removed composer overlap with answer content. At390px the workspace has no horizontal overflow and axe reports no violations in light and dark themes.
- `knowledge.spec.ts` passes with local history search, suggested prompt, persistent conversation and mobile axe coverage. The three streaming tests pass for keyboard submission, cancellation/recovery, idempotent lost completion and data erasure. Frontend unit suite and production build pass.
- Next: assistant answer/code-block controls, then improve remaining AI review, repository intelligence, knowledge and collaboration screens while preserving their APIs. The broader transformation and all-theme acceptance remain incomplete.

### Assistant fenced code blocks (2026-12-16)

- Added language-labeled fenced code blocks with copy feedback and expand/collapse controls to assistant and knowledge Markdown. Rendering stays escaped/text-only; unsafe HTML/images remain excluded.
- Verified copy, language, and expand/collapse in unit tests and in the saved knowledge-document browser workflow. Clipboard contents were read back, and the 1440px block capture is `docs/assets/liquid/assistant/assistant-codeblock-1440.png`.
- Frontend suite (5 files/11 tests), production build, and Docker Chromium knowledge workflow pass. Further assistant and route work remains.

### AI code review workspace (2026-12-16)

- Reorganized the real review form and jobs into a responsive split workspace: source/context composer, provider disclosure, recent job history and one focused result pane. New submissions open their returned review; history choices remain URL-addressable and replace the query so browser Back still leaves the page normally.
- Kept asynchronous job polling, request idempotency, explicit external-processing consent, cancel/retry, versioned finding resolution/dismissal, severity filtering and remediation copy behavior. The source remains explicitly unexecuted. No review API or permission changes.
- Docker Chromium project workflow verifies a completed deterministic demo finding, resolved/reopen controls, history selection, axe in both light desktop and dark mobile, and 390px no-overflow. Reviewed screenshots are `docs/assets/liquid/reviews/review-workspace-light-1440.png` and `review-workspace-dark-mobile-390.png`.
- Frontend 5-file/11-test suite and production build pass. Remote Actions for `0c60dc5` report backend/frontend success and the integration Browser regression step failed; test-level logs are inaccessible via the managed log endpoint. The local workspace flow passes; keep assertions/security unchanged and continue investigating.

### Repository intelligence workspace (2026-12-16)

- Reorganized repository browsing into a source connection card, connected repository snapshot cards, and a separate keyword/vector search pane. Existing live repository, branch, commit, pull request, diff, index and embedding data remain API-backed. Provider capability text reflects the access currently available to the user.
- Preserved explicit embedding-provider consent, branch selection, sync/disconnect operations, indexing state and source citations. No fake index progress or asynchronous-job claim was introduced; snapshot indexing behavior remains as implemented by the backend.
- Docker Chromium verifies fixture connect/index/search and cited source results, AI retrieval, disconnect and citation removal. Axe passes at desktop light and 390px dark; no mobile horizontal overflow. Reviewed captures: `docs/assets/liquid/repositories/repository-workspace-light-1440.png` and `repository-workspace-dark-mobile-390.png`.
- Frontend 5-file/11-test suite, production build and repository browser flow pass. Continue with knowledge, collaboration, notification/settings and full responsive/theme acceptance.

### Collaboration workspace (2026-12-16)

- Refined the collaboration route into a channel rail, clear conversation panel, live/presence status, bounded message feed, practical composer, notification inbox and recent activity cards. The composer and navigation fit at 390px without page overflow.
- Kept message history/edit/delete, mention, typing, explicit read cursor, reconnect, private-channel membership grants, notification read/preferences and workspace data on existing APIs. No private metadata/access or websocket checks changed.
- Docker Chromium two-browser workflow passes with the full public/private message, notification, offline catch-up, access-revocation and session-logout assertions. Axe passes at desktop light and mobile dark; a mobile geometry assertion confirms the composer clears the bottom dock. Focused run:22.0s. Reviewed `docs/assets/liquid/collaboration/collaboration-light-1440.png` and `collaboration-dark-mobile-390.png`.
- The remote `6f5e085` integration browser step failed despite backend/frontend success; managed logs do not show the test-level failure. The same reconnect/private-access flow has passed locally multiple times in18–23s. Keep security assertions and retries unchanged.

### Knowledge workspace (2026-12-16)

- Reframed the existing knowledge route as a responsive document library and editor workspace. The library searches title, author and tags; selected documents update the URL and show version/author/date details. The editor and safe Markdown preview share a desktop split view and stack on mobile.
- Preserved the existing document save/archive/revision APIs, project association, retrieval behavior and safe Markdown/code block rendering. Historical revisions remain read-only and excluded from current retrieval. No backend contract or security behavior changed.
- Verified frontend unit tests (5 files/11 tests), TypeScript production build, and the backend-backed Docker Chromium knowledge flow (1). It covers document create/save, search and empty results, project association, revision snapshots, safe code block display, assistant retrieval and private history. Axe reports zero findings in the workspace at desktop light and mobile dark; 390px page width has no horizontal overflow.
- Reviewed captures: `docs/assets/liquid/knowledge/knowledge-workspace-light-1440.png` and `knowledge-workspace-dark-mobile-390.png`. Remaining: notification/settings route polish and comprehensive all-route theme, reduced-motion/transparency, keyboard, viewport and performance acceptance. Full redesign remains unfinished; `main` is untouched.

### Notification center and preferences (2026-12-16)

- Added the existing workspace notification preference to the global notification center with an immediate optimistic toggle and server-error rollback. Event kind labels, unread/read filters, individual and bulk read actions, count updates, and a useful empty state remain visible in the responsive popover.
- Added a contextual conversation link for message notifications. The backend returns a channel ID only for message events already visible through the current-grant-filtered inbox query. The private-channel regression confirms the notice and its destination disappear after access revocation. No event types or destinations are fabricated.
- Axe found an invalid ARIA label on the notification status marker and a light-mode contrast failure in its event-kind label; corrected both. The same shell audit found command-palette category labels below 4.5:1; all command result labels now use the main text token. Assertions remain unchanged.
- Verification: Ruff and the focused backend collaboration/private-channel suite pass (14 tests); frontend unit suite (5 files/11 tests) and production build pass. Docker Chromium search/settings and two-browser collaboration flows pass (2). Coverage includes preference persistence after reload, desktop/mobile empty-state axe checks, populated notification axe, contextual navigation, private access denial/grant/revocation, and the existing message/read/reconnect workflows.
- Reviewed captures: `docs/assets/liquid/notifications/notification-center-light-event-1440.png` and `notification-center-dark-mobile-390.png`. Remaining work: comprehensive route-level responsive/theme/accessibility/performance acceptance and the wider product backlog; `main` is untouched.

### Account and workspace settings (2026-12-16)

- Reworked account settings into a responsive profile and security workspace, with a clear verified-email state and the existing password, session and recovery controls. The account flow remains backed by existing APIs.
- Added active-workspace identity and role context. Owners/admins can rename through the existing workspace endpoint; other roles get a read-only explanation. Creation and invitations remain available, and the active workspace is excluded from the other-workspaces list.
- Axe exposed a low-contrast review status badge during the broader workspace journey; it now uses a theme-aware readable pill. Browser assertions remain unchanged.
- Docker Chromium account flow passes profile edit, password change, session revoke and recovery navigation. Workspace flow passes onboarding/project/review coverage, role-gated workspace rename, desktop-light and mobile-dark axe checks, and 390px overflow checks. Frontend unit tests and production build pass.
- Reviewed captures: `assets/liquid/settings/account-settings-light-1440.png`, `account-settings-light-mobile-390.png`, `workspace-settings-light-1440.png`, and `workspace-settings-dark-mobile-390.png`. The complete redesign and all-route acceptance remain unfinished.

### Cross-route acceptance fixes (2026-12-16)

- A broader browser run exposed disabled action buttons whose default opacity reduced dark-theme contrast below WCAG AA. Scoped the disabled-state opacity correction to collaboration read actions; collaboration two-browser access/reconnect assertions remain unchanged and pass.
- Repaired the pagination journey to select its Issues view explicitly after opening a project (projects default to Overview). It now asserts the API-reported total of 54 matches on both pages, verifies 50 then 4 rendered rows, and continues to check priority/search filtering and page bounds.
- Focused Docker Chromium collaboration and pagination flows pass. Frontend unit tests (5 files/11 tests) and production build pass. The 15-test suite had 13 passes; two later cases were impacted by the documented 15 registrations/5 minutes limit after prior runs. A clean isolated stack could not start because Docker ran out of filesystem space. No throttles, retries or security assertions were relaxed.

### Release acceptance: theme switch contrast

The landing workflow now checks page width in light and dark at 320, 360, 375, 390, 430, 768, 1024, 1280, 1440 and 1920 px. The rebuilt app passed, including the original dark axe and keyboard focus checks. Shared button backgrounds now apply with their foreground colors on theme change. This is landing and shared control coverage; the full route and interaction matrix remains open.

### Dedicated My Work

The workspace navigation and command palette open a dedicated list of the signed-in user's assignments. The list uses workspace-authorized data and keeps status and paging in the URL. Issue links open the existing drawer. Chromium on the native test stack verified desktop light and 320 px dark axe, narrow-screen overflow, refresh, and Back from the issue detail. Reviewed synthetic captures are in `assets/liquid/my-work/`.

### Review notification destinations

Completed and failed review notices now include an authorized review link while the review exists. Chromium verified the completion-to-review navigation and no axe findings scoped to the open notification panel. Reviewed synthetic capture in `assets/liquid/notifications/review-notification-light.png`.

### Release route sample

Chromium sampled 25 public and protected views in both themes at nine widths, with axe at 320 and 1440 pixels. The 450 page-width checks and 100 axe scans found no issues in the sampled states. See [release acceptance evidence](testing/RELEASE_ACCEPTANCE.md) for the dataset, route list, lab timings and coverage limits.

Opening panels now keep their text opaque during the existing entrance movement. The hosted push isolated a timing-dependent contrast failure in the collaboration notification helper text. Local Chromium verified opening opacity and the original contrast assertions in the focused Compose collaboration and landing cases.

### Engineering analytics

Workspace and project analytics use the existing light and dark surfaces. The completion chart has equivalent daily totals, and managers can export the scoped report. The focused browser path checked project filtering, CSV download and axe at desktop light and 320 px dark, with no 320 px page overflow. See [desktop](assets/liquid/analytics/light-1440.png) and [mobile](assets/liquid/analytics/dark-320.png) synthetic fixture captures.

### Premium frontend audit and shell loading

The [premium frontend audit](PREMIUM_FRONTEND_AUDIT.md) records the release baseline, route sample, screenshots and measured entry sizes. The workspace shell now shows a static loading state and skip links focus the main landmark. Settings code loads on demand. At tablet widths, dashboard metrics use two columns and setup completion labels stay on one line. The production entry went from 334.38 to 322.52 kB JavaScript and from 53.65 to 36.38 kB CSS.
