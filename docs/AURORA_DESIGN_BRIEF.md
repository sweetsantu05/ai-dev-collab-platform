# DevCollab Aurora: enterprise frontend direction

Aurora refines the existing DevCollab AI identity. The geometric mark, bundled Geist and JetBrains Mono fonts, violet action color, graphite dark theme, real workspace data, and Liquid navigation materials remain the foundation. The product should feel calm and precise while keeping dense engineering work readable.

## Visual audit and priorities

The [premium frontend audit](PREMIUM_FRONTEND_AUDIT.md) covers six public routes and seventeen authenticated views. Its screenshots and the current synthetic overview were reviewed for this brief. These are sampled states, not a claim that every interaction has been visually accepted.

| Screen family | Three highest-priority weaknesses seen in the sampled views | Direction |
|---|---|---|
| Shared shell | Navigation categories mixed analytics with daily work; 9px group captions were hard to scan; compact links depended on visually hidden text for their name | Organize by work context, use readable captions, and give every compact link an explicit accessible name |
| Dashboard | Setup can lead the page ahead of assigned work; some metric cards have no direct destination; several panel labels use very small uppercase text | Keep the completed data hierarchy and onboarding, then make the key work journeys direct and improve secondary text |
| Projects and issues | Filters can consume space above the list; issue metadata competes with the title; the drawer has many editable properties before discussion | Keep server filtering and versioned edits, then make dense list reading and drawer section order clearer |
| AI and repositories | Long responses can compete with composer space; repository state and actions need stronger grouping; large result lists need keyboard and touch acceptance | Keep grounded citations and actual indexing states, then refine reading, navigation and bounded result controls |
| Collaboration and analytics | Message controls crowd compact layouts; unread state needs clear non-color cues; chart and report controls can feel disconnected | Keep private-grant checks on the server and present action, status, and context together |

The project issue toolbar now keeps search visible at compact widths and reveals the other server-backed filters on demand. A count on the toggle shows selected advanced filters while the controls are collapsed. Desktop retains the full toolbar.

## Foundation implemented in this checkpoint

- A 232px desktop rail gives content more room. Workspace, Engineering, Collaboration, and Insights & team now match the existing destinations. Analytics remains available to its existing authorized users. Role checks for audit are unchanged.
- Navigation labels are 13px and section captions 10px. The active link gains a slim accent rail alongside its existing icon, text, and page state. Compact links have explicit names and visible keyboard focus.
- Semantic tokens now cover a raised surface, control radius, press duration, focus ring, and shell layer ordering in both themes. Existing 4px spacing and material roles remain.
- Dashboard secondary links update their surface and text together on theme changes. The former background transition could briefly show a pale surface behind dark-theme text.

## Material and interaction rules

Keep navigation and overlays translucent, with opaque fallbacks from the existing appearance system. Keep tables, cards, code, documents, and conversations on solid surfaces. Use motion to show control feedback and movement between layers. Reduced motion and reduced transparency remain first-class settings. Use the current semantic success, warning, danger, accent, and text tokens in both themes. Do not create new component variants until repeated screens need the same behavior.

## Next work

The next checkpoint opened the existing project form and My Work directly from the dashboard. It preserved the existing role gate and real counts.

The following repository checkpoint added a return path and focus recovery for selected deep links, including removed connections. It retained the existing provider and workspace permissions.

Emulated-touch board acceptance now covers the existing status-selector movement and card opening at 390px. A light warning-token contrast correction came from inspecting that state. Physical gesture behavior remains open.

1. Audit large project and repository lists with keyboard and touch input, including filter changes, focus return, horizontal board scrolling, and errors.
2. Refine compact empty and error states, then compare screenshots across public, work, AI, collaboration, and administration routes.
3. Reassess JavaScript, CSS, rendering, accessibility, and motion on the exact release candidate. The prior local LCP sample is a historical baseline.

The separate project-scoped assistant retrieval requirement remains a backend gap and is not implied by this design work.
