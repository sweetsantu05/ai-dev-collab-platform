# Premium frontend v2: Phase 1 audit

## Board theme contrast follow-up

The hosted push run for `947f499` (`51525583765`) found one workspace-browser axe failure at the immediate dark-theme scan: lane labels measured 3.24:1 against a partially transitioned lane background. Its PR run `51525591796` passed all 15 browser cases. The board lane now changes background color with its text while keeping border/shadow transitions. The existing workspace journey passed twice locally with the original axe assertion and the production build passed. This correction does not alter issue state or board movement.

## Baseline and method

The baseline is `0bf099eea3d1d19109822e7adf9580ee2f7b140f`, the PR #1 merge on `main`. Its push Actions run `51338858648` passed. Audit work is on `feature/premium-frontend-v2`; the previous development branch is preserved. Older continuation text that describes PR #1 as open or `main` as untouched is historical, not the current branch state.

A fresh migrated SQLite database, one synthetic owner, workspace, project, four issues, channel/message, knowledge document, demo review and fixture repository supplied the populated screens. No live provider or private repository was used. FastAPI and Vite ran locally on ports 18082 and 15176. [`premium-v2-audit.mjs`](../../frontend/scripts/premium-v2-audit.mjs) captured six public routes and 21 authenticated route/view variants at 390, 768 and 1440 px in light and dark themes: 162 screenshots. The [machine results](../assets/liquid/premium-v2-before/results.json) recorded no page width overflow, broken images, page exceptions or axe violations in those normal sampled states. The sweep covers rendered views, not every permission, loading or interaction state.

[`premium-v2-states.mjs`](../../frontend/scripts/premium-v2-states.mjs) sampled four additional 390 px states. The [state results](../assets/liquid/premium-v2-before/state-results.json) found three structural axe cases:

| State | Observed issue | Capture |
|---|---|---|
| First workspace, empty | `landmark-complementary-is-top-level`: `.workspace-preview` is an `aside` nested in main | [Empty workspace](../assets/liquid/premium-v2-before/workspaces-empty-light-390.jpg) |
| Workspace loading | `landmark-one-main` and `page-has-heading-one` during the captured pending state | [Loading](../assets/liquid/premium-v2-before/workspace-loading-dark-390.jpg) |
| Workspace request error | `page-has-heading-one`; the page shows the API error and Retry without page context | [Error](../assets/liquid/premium-v2-before/workspace-error-dark-390.jpg) |
| Project search, no match | No axe finding in this sample; the empty result remains within the viewport | [Empty projects](../assets/liquid/premium-v2-before/projects-empty-dark-390.jpg) |

The connected [repository at 390 px](../assets/liquid/premium-v2-before/repositories-light-390.jpg) includes a disabled Generate embeddings action when the local embedding service is unavailable. The screenshots were reviewed for the [landing page](../assets/liquid/premium-v2-before/landing-light-390.jpg), [authentication](../assets/liquid/premium-v2-before/login-dark-390.jpg), [desktop overview](../assets/liquid/premium-v2-before/overview-light-1440.jpg), [mobile overview](../assets/liquid/premium-v2-before/overview-dark-390.jpg), [tablet projects](../assets/liquid/premium-v2-before/projects-dark-768.jpg), [mobile board](../assets/liquid/premium-v2-before/board-dark-390.jpg), [issue drawer](../assets/liquid/premium-v2-before/issue-detail-dark-390.jpg), [assistant](../assets/liquid/premium-v2-before/assistant-light-390.jpg), [repository](../assets/liquid/premium-v2-before/repositories-light-390.jpg) and [analytics](../assets/liquid/premium-v2-before/analytics-light-390.jpg). The full capture directory holds the other routes and theme/width pairs.

## Visual and interaction findings

- The existing Liquid/Aurora shell, bundled typography, semantic color tokens and solid reading surfaces are coherent. At 768 px the full sidebar leaves a narrower work area; project cards have substantial unused space in sparse data.
- The mobile board begins near the fixed dock. Its first visible card is partially covered in the initial viewport, although scrolling reveals it and page width stays within 390 px. Test dock clearance with keyboard focus and touch status changes before altering the board.
- The issue drawer presents many editable properties before discussion and related work. The [390 px capture](../assets/liquid/premium-v2-before/issue-detail-dark-390.jpg) shows a tall form; prioritize title/status and separate secondary metadata without changing version checks.
- The assistant and review surfaces share a very long mobile page. In the assistant capture, the review form and findings still follow the conversation. Give each task clearer orientation while retaining streaming, consent, citations and request identity.
- Repository connection, indexing and retrieval controls stack ahead of source content on mobile. The disabled embedding action needs contextual explanation in addition to its disabled state.
- The mobile analytics page renders many small cards, including empty histories, before exports. Group related measures and keep empty historical values explicit. The chart has a daily totals text alternative, which should remain.
- The landing page communicates real capabilities and uses genuine synthetic product previews, but its mobile narrative is long. The desktop overview has several cards competing with the personal work list; preserve its actual counts and direct destinations while refining hierarchy.

## Baseline build and timing

`npm run build` passed with the locked local dependencies. Vite reported main JS **322.52 kB / 102.13 kB gzip**, main CSS **36.98 kB / 8.35 kB gzip**, deferred Projects JS **42.56 kB / 10.37 kB gzip**, and deferred Projects CSS **14.54 kB / 3.21 kB gzip**. These are build artifact sizes, not transferred route totals.

[`premium-v2-performance.mjs`](../../frontend/scripts/premium-v2-performance.mjs) made three fresh-context trials per route and width against the local Vite development server, Chromium headless, no CPU or network throttling. A separate synthetic account signed in before each protected trial. The [raw results](../assets/liquid/premium-v2-before/performance.json) confirm the observed route. Medians:

| Route | Width | FCP | LCP | Observed CLS |
|---|---:|---:|---:|---:|
| Landing | 390 px | 584 ms | 848 ms | 0.0128 |
| Landing | 1440 px | 624 ms | 1096 ms | 0.0137 |
| Overview | 390 px | 500 ms | 1376 ms | 0.0044 |
| Overview | 1440 px | 552 ms | 1604 ms | 0.0292 |

This small development-server sample cannot establish production Core Web Vitals, INP or low-power-device frame rates. A production build, throttled device profile and interaction measurements are needed before optimizing.

## Prioritized implementation checklist

1. **P0 — accessibility states:** repair the empty-workspace landmark and give loading/error screens a main landmark and clear page heading. Add focused axe assertions for those states without relaxing current checks.
2. **P1 — shared components and shell:** review form/control, empty/error, dialog and pagination primitives against the same semantic tokens; test keyboard focus, reduced motion/transparency, the 768 px rail and mobile dock clearance.
3. **P1 — work and AI task hierarchy:** make issue drawer editing easier to scan; verify dense-board touch/keyboard alternatives; separate assistant and review reading paths; move repository source content nearer to its controls.
4. **P1 — analytics and public journeys:** group analytics sections without hiding data, shorten the mobile landing narrative, and preserve actual product screenshots and authentication recovery paths.
5. **P2 — performance:** measure a production build and interaction latency, investigate long-route rendering and request duplication, then optimize only observed bottlenecks.

The existing landing Chromium workflow passed, including its ten-width overflow and keyboard screenshot-dialog focus checks. All 11 frontend unit tests and the TypeScript/Vite build passed. Audit commit `c384e1a` passed hosted push `51520544755` and PR `51520576578` runs. Physical touch, assistive-technology reading, browser zoom, every error/permission state, reduced-motion/transparency combinations, large data sets and all-route keyboard checks remain open.

## First correction checkpoint

The first-workspace setup preview now uses a named section inside main. The initial app loader and workspace pending state have a main heading, and the workspace request failure has a contextual heading above its existing alert and Retry action. The [after-state results](../assets/liquid/premium-v2-after/state-results.json) cover initial loading, workspace loading, workspace failure, first-workspace empty and project-search empty at 390 px. All five sampled states had zero axe violations and no horizontal overflow. Compare the [before loading](../assets/liquid/premium-v2-before/workspace-loading-dark-390.jpg) and [after loading](../assets/liquid/premium-v2-after/workspace-loading-dark-390.jpg), [before error](../assets/liquid/premium-v2-before/workspace-error-dark-390.jpg) and [after error](../assets/liquid/premium-v2-after/workspace-error-dark-390.jpg), and [before first workspace](../assets/liquid/premium-v2-before/workspaces-empty-light-390.jpg) and [after first workspace](../assets/liquid/premium-v2-after/workspaces-empty-light-390.jpg). The audit findings above remain the preserved baseline; the three state-specific structural issues are corrected in this follow-up sample.

## Shared control follow-up

The baseline [light mobile repository](../assets/liquid/premium-v2-before/repositories-light-390.jpg) showed a disabled Generate embeddings action without an explanation near the button. The updated [light desktop](../assets/liquid/premium-v2-after/repository-disabled-light-1440.png) and [dark mobile](../assets/liquid/premium-v2-after/repository-disabled-dark-390.png) captures show the reason supplied by the current capability response. Shared disabled buttons use semantic muted colors and an alternate surface instead of fading all content. The existing repository browser journey passed both theme axe scans, 390 px width, indexing and source citations, and now asserts the capability-dependent button state. This is a visual and accessible-label improvement; it does not establish live embedding availability.

## Tablet shell checkpoint

[`premium-v2-shell.mjs`](../../frontend/scripts/premium-v2-shell.mjs) creates a synthetic workspace/project through the real API and captures the Projects route at 768 and 1024 px in both themes: [light 768](../assets/liquid/premium-v2-after/projects-light-768-tablet-rail.jpg), [dark 768](../assets/liquid/premium-v2-after/projects-dark-768-tablet-rail.jpg), [light 1024](../assets/liquid/premium-v2-after/projects-light-1024-tablet-rail.jpg), [dark 1024](../assets/liquid/premium-v2-after/projects-dark-1024-tablet-rail.jpg). The [results](../assets/liquid/premium-v2-after/tablet-rail-results.json) report no full-page axe violations, horizontal overflow or clipped navigation links. The 768 px rail/main widths measured 188/529 px; at 1024 px they measured 220/742 px. The existing command-palette workflow passed with its tenant/theme/keyboard checks and a new tablet rail geometry assertion. This samples one project listing, not every tablet route or zoom level.

## Issue editor grouping

The [baseline mobile drawer](../assets/liquid/premium-v2-before/issue-detail-dark-390.jpg) stacks every editor property in a single sequence. The updated drawer shows the common [Workflow group at 390 px dark](../assets/liquid/premium-v2-after/issue-edit-dark-390.jpg), [320 px light](../assets/liquid/premium-v2-after/issue-edit-light-320.jpg), [320 px lower sections](../assets/liquid/premium-v2-after/issue-edit-light-320-bottom.jpg), and [1440 px light](../assets/liquid/premium-v2-after/issue-edit-light-1440.jpg). [`premium-v2-issue.mjs`](../../frontend/scripts/premium-v2-issue.mjs) creates the fixture through real APIs. Its [results](../assets/liquid/premium-v2-after/issue-edit-results.json) show zero full-page axe violations and page overflow in those three samples. At 320 px the planning fields become one column to leave space for the native date control. The existing workspace journey passed issue edit, markdown preview, dependency, focus return, 390 px axe and the new fieldset assertions. The sprint touch journey passed status persistence, scoped axe and a keyboard focus check above the dock. The command-palette journey passed width checks at all ten requested widths. These are emulated browser checks, not physical touch or screen-reader acceptance.

## Private conversation revocation follow-up

The tablet-shell PR run `51524095200` failed one of 15 browser cases: the recipient's private-channel status was not visible within five seconds after revocation. The backend socket rechecks permission on a two-second poll; the recipient's channel list refreshes independently and could remove the selected channel before the socket status renders. The UI now retains a generic unavailable state for an explicitly selected missing channel. The strengthened browser case checks the revocation DELETE 204, recipient message GET 404, status and private-message absence, and a stale private deep link. The live-status wait allows 15 seconds under CI load; it still requires the status, with no retry or access-rule relaxation. The focused local two-browser workflow passed.

The [390 px dark stale-link capture](../assets/liquid/premium-v2-after/private-channel-unavailable-dark-390.png) shows the generic heading and next action without the private channel's title or content. Full-page axe and width checks pass in the focused browser journey. The same unavailable component renders for a live socket closure and an explicit channel selection missing from the refreshed list.
