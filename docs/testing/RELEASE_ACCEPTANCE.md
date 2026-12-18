# Release acceptance evidence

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
