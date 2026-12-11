# DevCollab Liquid: visual audit

Baseline cbfd33d, Chromium on the real Docker application,2026-12-11. Fixtures contain synthetic accounts/projects/issues/messages/knowledge and the labeled demo reviewer. No external provider calls. Evidence: `assets/liquid/before/results.json` and28 sanitized JPEG screenshots. Six public routes,15 protected route/view variants, four additional dark screens and320/390/768px overview checks. These are sampled states, not every interaction or complete WCAG acceptance.

Observed defects:

- Flat full-height sidebar and edge-to-edge header; weak separation between navigation and content. No grouped information architecture or deliberate mobile navigation.
- Generic system typography (Inter declared but not supplied), inconsistent vertical rhythm, underspecified status treatments and sparse dashboard hierarchy.
- Board controls dominate cards, tiny reorder targets and lanes lack clear section hierarchy. Axe identified heading-order failures in both sampled themes.
- Messaging uses a nested complementary landmark. Axe identified this structural defect in both themes. Unread state is functional but visually undifferentiated.
- AI tools, conversation recovery, knowledge controls and review submission share a long page without enough progressive disclosure. Detailed task workspaces remain redesign work.
- Public/authentication screens use a generic two-column layout and a mostly empty promotional box. No genuine product showcase or distinct branding.
- No reduced-transparency preference, no actual bundled font, and the desktop sidebar collapse only slightly changes width. Appearance, profile and notification discovery need refinement.

Baseline automated observations: no page-level overflow at the captured widths; no uncaught page errors. Four captured cases contain axe violations (board/messaging, light/dark). This does not prove other states accessible. Initial audit automation interrupted session refresh by reloading immediately; it was corrected to initialize theme before navigation and require authenticated route retention. Invalid captures were overwritten, and private session state stays in /tmp.

Design direction: original DevCollab Liquid geometry; porcelain/obsidian canvas; restrained violet/glacier accents; floating navigation material; opaque reading/data surfaces; compact professional typography; deliberate mobile dock and focus-managed drawer. Retain every existing API/permission/idempotency boundary.

Official Apple references supplied in LIQUID_GLASS_BRIEF.md were requested through managed networking. All four returned tunnel403. They were not studied remotely or bypassed; the implementation follows the material hierarchy explicitly described in the user's brief. This is web-native translucent CSS, not native Liquid Glass rendering or physical refraction.

Contribution inspection: main remains the default branch; PR#1 is open/draft against main, while implementation commits are on the development branch. Existing author attribution is preserved. GitHub commit API maps the checked e73405d author and committer to sweetsantu05; association is recognized for that commit. No private email was printed or changed. Feature-branch commits generally enter the GitHub contribution graph after reaching the default/eligible branch and satisfying GitHub attribution criteria; no author rewrite, timestamp fabrication or automatic merge is appropriate.
