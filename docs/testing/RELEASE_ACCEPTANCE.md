# Release acceptance evidence

## PostgreSQL v1 API timing sample

On 2026-12-28, `scripts/measure_v1_baseline.py` ran inside the isolated `devcollab-v1-check` backend container on the `75f7a7f` code. It created a new synthetic workspace/project with 120 issues, warmed each route once, then made 24 checked HTTP requests with four client threads per workload. Every request returned the expected 50-issue page or 120-issue analytics count. Timing includes local HTTP, FastAPI and PostgreSQL on a shared Cloud host. Other development containers were present. The observed rate is the short burst's completed requests divided by wall time; it is not sustained throughput.

| Workload | Median | p95 (nearest rank) | Observed short-burst rate |
|---|---:|---:|---:|
| Second issue page, 50 of 120 records | 31.85 ms | 42.95 ms | 115.5 requests/s |
| Project analytics, 120 issues | 55.70 ms | 81.12 ms | 65.1 requests/s |

Reproduce only against a local development/test API with `docker compose exec -T backend python - < scripts/measure_v1_baseline.py`. The script creates new synthetic records and does not delete existing data. This fixture does not measure a loaded WebSocket population, large repository indexing, provider latency, memory pressure or production capacity.

After the notice-socket change, the same script ran once on a separate fresh `devcollab-v1-live` PostgreSQL project: page median/p95 42.12/57.54 ms at 86.7 requests/s observed, and analytics median/p95 70.11/116.36 ms at 49.8 requests/s observed. The host and fixture databases were not controlled to isolate the code change, so these two short samples are not a causal performance comparison. Notification-socket population load remains unmeasured.

## Premium frontend v2 state sample

The merged `main` baseline is `0bf099e`; the [new audit](PREMIUM_FRONTEND_V2_AUDIT.md) sampled 162 normal route/theme/width states and four additional loading/empty/error states. The first correction checkpoint addresses three state-specific structural axe findings. Five 390 px after-state captures had zero axe violations and no page overflow. Existing account and workspace Chromium journeys, 11 frontend unit tests and the production build passed locally. This is a bounded sample, not complete WCAG or physical-device acceptance.

## Aurora compact issue filters, 2026-12-23

The existing 54-issue Chromium pagination workflow passed after adding mobile checks for an active urgent-priority filter, collapse/expand persistence, 390px scoped axe, page width, and desktop restoration. Its original search, paging and boundary assertions remained. The frontend unit suite passed 11/11. A synthetic issue-list fixture produced reviewed 390px light collapsed, light expanded, and dark collapsed captures. The two light states had zero scoped axe violations and no horizontal overflow. Frontend production build passed. Full combinations, physical touch, and all-route accessibility remain outside this sample.

## Aurora emulated-touch board, 2026-12-23

The existing sprint Chromium workflow passed with an additional authenticated 390px touch-emulation context: status-selector tap and persisted move, reload, issue drawer tap, backend status, board axe, and page width. A separate rendered capture found and corrected a 4.44:1 light high-priority pill contrast issue. The final mobile board had zero scoped axe violations and no horizontal overflow. Physical devices and gesture drag remain open. The prior repository commit `c0c4fe66b8b1ad2cb29b2303401c473a4e887a8f` passed hosted push `51296628813` and PR `51296640102`.

## Aurora repository recovery, 2026-12-23

The native Chromium repository workflow passed valid deep-link selection, returning with keyboard focus, and a stale link after disconnect. Its existing indexing, citations, project association, issue reference, and disconnect cleanup assertions remained. The real 390px dark error state had zero scoped axe violations and no horizontal page overflow. The production frontend build and all 11 unit tests passed. Exact-SHA hosted integration and physical touch remain unverified for this checkpoint.

## Aurora dashboard and theme follow-up, 2026-12-23

The existing Chromium navigation journey passed with direct project-form and My Work shortcuts, first-field focus, 390px project-form width, and scoped mobile axe. All 11 frontend unit tests and the production build passed. The review unit test's 5-second wait bounds its two asynchronous reads while preserving its retry, consent, and version assertions. The shell checkpoint push run `51293755159` passed. PR run `51293765448` failed a workspace axe check during dark-theme switching, reporting active-link contrast of 4.41:1. Navigation foreground and background now change together. The unchanged affected native workspace journey passed with its dark-theme axe assertion. Exact-SHA hosted checks are needed before release review.

## Aurora shell sample, 2026-12-23

On the current development branch after `89d3e58`, the frontend build, all 11 unit tests, and the native Chromium command-palette/navigation workflow passed. A fresh synthetic overview had six rendered checks across 390, 768, and 1440px in both themes. No horizontal page overflow or scoped axe violations were found, and the compact rail retained an accessible Analytics link. The light/dark screenshots and scope are documented in [premium frontend audit](../PREMIUM_FRONTEND_AUDIT.md). This does not replace the exact-SHA hosted release gates or the remaining route, touch, and assistive-technology acceptance.

## Browser and accessibility

Source tested: `543254396fe96a49480f45e8f80ad2890bc7c1ca`. The sample used system Chromium, the Vite development server, FastAPI and a newly migrated SQLite database with one synthetic workspace, project and assigned issue. No external providers were used.

Fifty view/theme pairs were sampled. The viewport widths were 320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920 pixels. All 450 page-width checks stayed within the viewport. Both themes had axe scans at 320 and 1440 pixels for each view. The 100 scans reported no violations.

- Public states covered landing, sign-in, registration, email verification, password recovery and reset.
- Protected states covered onboarding, dashboard, My Work, projects, overview, issues, issue drawer, Kanban, backlog, sprints, assistant, code review, repository browser, knowledge, collaboration, team, workspaces, account, and a missing route.
- The separate focused workflows exercised persisted assignments, Back and refresh, keyboard focus return, and review notification navigation. Captures are in [My Work](../assets/liquid/my-work/) and [notifications](../assets/liquid/notifications/).
- The command palette and tenant-switch browser journey passed with `VISUAL_REGRESSION=1` on the same native stack. It matched the checked-in light and dark desktop topbar snapshots and the light mobile dock snapshot.

The sampled views do not cover every loading, mutation, failure or permission state. This was Chromium automation with focused keyboard assertions. Assistive technology, physical touch, virtual keyboards, cross-browser visual regression and complete accessibility acceptance remain open.

## Local landing timing sample

Three fresh browser contexts per width visited the public landing page over localhost with no CPU or network throttling. Measurements came from browser performance entries over an approximately 1.2-second post-load observation window. Responsive audit activity was running on the same host. These are short development-server lab samples.

| Viewport | FCP samples | LCP samples | Observed layout-shift sum |
|---|---|---|---|
| 390 × 844 | 688, 660, 800 ms | 1304, 1040, 1224 ms | 0.0137 each |
| 1440 × 900 | 476, 512, 528 ms | 1092, 1040, 1016 ms | 0.0137 each |

Production bundle size was 333.65 kB for the main JavaScript entry, or 104.68 kB gzip according to Vite. Route chunks and assets load separately. Production performance, representative backend throughput and real-user Core Web Vitals remain unmeasured in this session.

## Release-candidate lab checks

- The PostgreSQL rehearsal provisions a randomly named database. It checks blank and stale schemas, a failed migration followed by successful repair, pool checkout exhaustion and readmission, and connection refusal with independent liveness. It drops only the database it created. Run it with `docker compose exec -T backend python - < scripts/verify_release_database.py`.
- Native Chromium verified transfer controls in both directions and repository association at 390 pixels. The repository panel passed scoped axe and the page-width assertion. The checked-in screenshot is a panel crop from the running application.
- The Vite build for the project association checkpoint reported a 334.38 kB main JavaScript bundle, 104.87 kB gzip. Route chunks are separate.
- After the readiness changes, the full backend suite passed 116 tests with 89% statement coverage. The native Chromium suite passed 14 workflows and skipped its PostgreSQL-only vector workflow. The CI integration suite runs that workflow against PostgreSQL with deterministic embeddings.

### Local backend timing sample

FastAPI and SQLite ran on loopback in the Cloud development environment. One synthetic project contained 120 issues, independently of the four-issue demo project. Pagination returned 50, 50 and 20 unique issues. After one warm-up request per endpoint, one HTTP client used four threads for 24 successful requests per workload. Other acceptance checks were running on the same host. These are end-to-end local wall-clock samples.

| Workload | Median | p95 |
|---|---:|---:|
| Second issue page, 50 of 120 records | 52.96 ms | 70.93 ms |
| Project analytics, 120 issues | 95.88 ms | 246.39 ms |

These measurements cover those two routes and fixture sizes. Larger datasets, PostgreSQL query plans, WebSocket load and production performance remain open.
