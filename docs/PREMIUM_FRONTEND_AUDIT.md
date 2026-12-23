# Premium frontend audit

## Aurora compact issue filters, 2026-12-23

The [collapsed light issue list](assets/liquid/aurora-filters/collapsed-light-390.png), [expanded light filters](assets/liquid/aurora-filters/expanded-light-390.png), and [collapsed dark issue list](assets/liquid/aurora-filters/collapsed-dark-390.png) were reviewed at 390px using a synthetic project and issue. Search remains available above results; the other filters open in two columns. The toggle reports one active priority filter even after collapse, and the 54-issue browser journey verified the filter selection survives collapse and desktop resizing. The light expanded and collapsed states had no horizontal page overflow or scoped axe violations. These samples do not cover every filter combination or physical touch.

## Aurora mobile board, 2026-12-23

The [390px board after an emulated touch move](assets/liquid/aurora-touch/board-after-touch-390.png) shows a persisted high-priority issue in Todo. The existing sprint browser test also verifies that tapping its card opens the issue drawer. A separate mobile axe scan initially found the light high-priority pill at 4.44:1. The shared light warning token was darkened; the final captured board had no horizontal page overflow or scoped axe violations. This is a Chromium touch-emulation sample. It does not certify physical gestures or every board drag state.

## Aurora repository recovery, 2026-12-23

The existing [repository workspace](assets/liquid/aurora-repositories/deep-link-light-1440.png) now has a visible return action when entered through a direct repository URL. After a synthetic disconnect, the [dark mobile error state](assets/liquid/aurora-repositories/unavailable-dark-390.png) presented a generic explanation, Retry, and Show all repositories. These screenshots were reviewed at 1440 and 390px. The dark 390px state had no horizontal page overflow or scoped axe violations. The existing repository browser test exercised both direct-link paths, focus return, indexing, source citations, and cleanup. Physical touch and large-list behavior remain separate acceptance work.

## Aurora dashboard journeys, 2026-12-23

The overview now gives allowed editors a direct New project action and gives everyone a direct assigned-work metric link. Viewers keep the project-list action. These destinations use existing pages, data and permissions. The query-driven form focuses Project name, and closing or saving removes `create=1`. A fresh synthetic owner, project and assigned issue were used in the [desktop overview](assets/liquid/aurora-dashboard/overview-light-1440.png), [dark mobile overview](assets/liquid/aurora-dashboard/overview-dark-390.png), and [dark mobile project form](assets/liquid/aurora-dashboard/create-project-dark-390.png). All three screenshots were manually reviewed. The metric showed one real assigned issue; it is not a hardcoded count. Full project-list and touch acceptance remain open.

The first shell PR run found an intermediate active-navigation contrast ratio of 4.41:1 during a dark-theme switch. The navigation's foreground and surface now change in the same frame. The existing workspace browser assertion at the switch remains unchanged and is the relevant regression gate.

## Aurora shell follow-up, 2026-12-23

The current feature branch began at `89d3e58`. The shared navigation now uses clearer group labels, larger rail text, named compact links, and a slim active rail. The completed onboarding and actual-data dashboard were retained. The overview's secondary action no longer animates its background separately from its text when changing themes.

Rendered synthetic [light desktop](assets/liquid/aurora/overview-light-1440.png), [dark desktop](assets/liquid/aurora/overview-dark-1440.png), [light tablet](assets/liquid/aurora/overview-light-768.png), and [dark mobile](assets/liquid/aurora/overview-dark-390.png) captures were manually inspected. All six light/dark captures at 390, 768, and 1440px had no horizontal page overflow or scoped axe violations. The screenshots used a fresh synthetic workspace and project, so their content differs from the earlier baseline captures. The dark mobile screenshot was taken after the app's theme control settled, and its AI Studio secondary action retained readable foreground and background colors.

The existing command-palette Chromium workflow passed with a new assertion that Analytics remains an accessible compact-rail link. This is a shell and overview sample, not full route or physical-device acceptance. [Aurora design direction](AURORA_DESIGN_BRIEF.md) lists the remaining visual work.

## Baseline and findings

Baseline `8245b01fd8ab3dd65520b059331f145ac14a853c` ran on a migrated local SQLite database with a synthetic workspace, project, issue and channel. Chromium checked rendered content on six public routes and seventeen authenticated views, including the dashboard, project overview, board, sprints, issue drawer, My Work, AI Studio, knowledge, repositories, collaboration, analytics, audit, team, workspaces, account and the missing route. The existing browser suite exercises the underlying workflows.

The shell’s glass navigation and solid reading surfaces already give the dashboard, board and document views a distinct hierarchy. Preserve those materials, the working command palette and the existing theme and motion preferences. Three concrete findings drove this checkpoint.

- A delayed workspace request left the main region nearly empty with a generic spinner. Workspace and route loading now use a static placeholder with one announced status. Decorative shapes stay out of the accessibility tree and contain no controls.
- At 768 px, four KPI cards narrowed the dashboard and the completion label broke across lines. The dashboard now uses two KPI and checklist columns at tablet widths and keeps the completion word whole.
- Workspace administration, account settings and their stylesheet loaded through the main entry. Settings now load on demand. Shared [workspace data hooks](../frontend/src/workspaceData.ts) retain the existing query keys, request cancellation and cache invalidation. Skip links in the public and workspace shells target a focusable main landmark.

## Screenshots and accessibility

- Baseline dashboard: [desktop light](assets/liquid/premium-audit/overview-light-1440.png), [desktop dark](assets/liquid/premium-audit/overview-dark-1440.png), [tablet dark](assets/liquid/premium-audit/overview-dark-768.png), [mobile dark](assets/liquid/premium-audit/overview-dark-390.png).
- Workspace refresh: [mobile before](assets/liquid/premium-audit/workspace-loading-before-390.png), [mobile after](assets/liquid/premium-audit/workspace-loading-after-390.png), [desktop after](assets/liquid/premium-audit/workspace-loading-after-1440.png).
- [Tablet dashboard after](assets/liquid/premium-audit/overview-dark-768-after.png) shows the two KPI columns and intact completion labels.

The delayed workspace state fit 320, 375, 390, 430, 768, 1024, 1280, 1440 and 1920 px. A dark, reduced-motion Chromium run reported zero scoped axe findings at 390 and 1440 px. The 768 px dashboard check also passed scoped axe. The workspace skip link focused the main region after keyboard activation.

The revised build passed 414 horizontal-width checks across the same 23 views, two themes and nine widths. That sweep checked layout bounds. It did not exercise overlays or every interactive state in each view.

## Production build and landing sample

| Entry asset | Baseline | Refined |
|---|---:|---:|
| JavaScript | 334.38 kB | 322.52 kB |
| JavaScript, gzip | 104.87 kB | 102.13 kB |
| Stylesheet | 53.65 kB | 36.38 kB |
| Stylesheet, gzip | 11.24 kB | 8.22 kB |

Both Vite builds used the same locked dependencies. The deferred settings bundle is 10.76 kB, or 3.13 kB gzip. The shared library chunk stayed about 164.35 kB.

Chromium 156.0.8078.79 loaded both production builds over loopback in fresh browser contexts. Five trials per build and width alternated baseline and candidate with no CPU or network throttling. Other browser checks shared the host. This sample compared the entry-boundary change. The tablet CSS is delivered with the dashboard route.

| Viewport | Median FCP before → after | Median LCP before → after | Median observed CLS |
|---|---:|---:|---:|
| 390 × 900 | 556 → 324 ms | 1028 → 928 ms | 0.0128 in both builds |
| 1440 × 900 | 468 → 512 ms | 1184 → 720 ms | 0.0137 in both builds |

The small local sample includes a slower desktop median FCP. Production INP, sustained route memory, physical touch, assistive technology and broader interaction screenshots remain open.

## Continue the audit

Review keyboard and touch handling in large issue and repository lists. Measure route loads, request duplication and rendering during workspace changes. Audit compact empty and error states in the knowledge, collaboration and repository workspaces. Keep the existing [release acceptance](testing/RELEASE_ACCEPTANCE.md) as a regression baseline.
