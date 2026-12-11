# DEVCOLLAB AI — LIQUID GLASS ENTERPRISE FRONTEND TRANSFORMATION

## 1. Project context

Repository: sweetsantu05/ai-dev-collab-platform

Current development branch: feature/devcollab-initial-platform

Latest reported implementation checkpoint: e73405d

Draft PR: #1

Previously verified:
- 91 backend tests.
- 10 frontend tests.
- 14 Docker browser workflows.
- Green backend, frontend and integration CI.

Inspect the actual current repository state before proceeding.

The project owner has manually inspected the running application and considers its existing frontend outdated.

Frontend visual quality and user experience are now the highest immediate development priority.

The original SPEC.md remains authoritative for application functionality.

This specification supersedes previous visual design instructions where they conflict.

## 2. Ultimate objective

Transform DevCollab AI into an exceptional, original, premium developer collaboration platform using an Apple-inspired Liquid Glass design language.

Combine:

- Apple Liquid Glass material quality.
- macOS-style spatial depth.
- iOS-style fluid interactions.
- Linear's professional project management.
- Vercel's developer-focused visual clarity.
- Raycast's keyboard-driven efficiency.
- Cursor's AI developer experience.
- Notion's knowledge workspace.
- Slack's collaboration usability.

Do not directly clone these products.

Create a distinctive DevCollab AI brand.

The experience should feel like a premium commercial SaaS product designed by a professional product design and frontend engineering team.

Do not settle for basic glassmorphism, a generic dashboard template or superficial CSS improvements.

Every screen, component, transition and interaction must contribute to a consistent visual system.

## 3. Mandatory design references

Study these official design resources when network access is available:

https://developer.apple.com/design/human-interface-guidelines/materials

https://developer.apple.com/documentation/TechnologyOverviews/liquid-glass

https://developer.apple.com/videos/play/wwdc2025/219/

https://developer.apple.com/videos/play/wwdc2025/356/

Use Apple's design principles concerning hierarchy, harmony, consistency, material depth, legibility and fluidity.

Liquid Glass must primarily form a functional navigation and control layer above content.

Do not make every surface transparent.

The implementation is a web-native interpretation of Liquid Glass, not an assertion that it uses Apple's native rendering technology.

## 4. Preserve existing engineering functionality

Before editing:

- Inspect Git status and history.
- Preserve uncommitted work.
- Read AGENTS.md.
- Read RESUME_WORK.md.
- Read FEATURE_MATRIX.md.
- Read relevant SPEC.md sections.
- Inspect frontend components, routes, API client and tests.
- Inspect current design system if one exists.

Preserve:

- Authentication and secure sessions.
- Workspace RBAC.
- Tenant isolation.
- Projects and issues.
- Kanban and sprint management.
- AI code reviews.
- Assistant streaming.
- Request idempotency.
- Assistant recovery and privacy.
- External processing consent.
- RAG and embeddings.
- Repository intelligence.
- Knowledge revisions.
- Real-time messaging.
- Private-channel authorization.
- Persistent read cursors.
- Notification functionality.
- Permission-race protections.
- Existing database data.
- Backend and frontend regression coverage.

Never replace working functionality with mocked UI.

Never weaken security to simplify the frontend.

## 5. Actual visual audit

Start the application.

Use Chromium or available browser automation to inspect every reachable route.

Capture sanitized before-redesign screenshots.

Identify:

- Outdated visual patterns.
- Inconsistent spacing.
- Weak typography.
- Poor hierarchy.
- Unprofessional colors.
- Layout problems.
- Mobile overflow.
- Accessibility defects.
- Unclear navigation.
- Unresponsive interactions.
- Missing loading and empty states.
- Poor developer workflows.

Create a concise UI_UX_AUDIT.md.

Create DESIGN_SYSTEM.md.

Create UI_UX_PROGRESS.md for resumable implementation.

Do not spend the entire execution budget planning.

Begin visual implementation promptly.

## 6. Visual identity — DevCollab Liquid

Create an original brand identity called DevCollab Liquid.

Design:

- Original geometric logomark.
- Refined wordmark.
- Favicon.
- Application icon.
- Consistent branded loading indicator.
- Original ambient visual assets.
- Distinctive but restrained visual language.

Use a sophisticated developer-focused palette.

Dark theme:
- Obsidian base: approximately #0C0E17.
- Graphite surfaces: approximately #181C28.
- Aurora violet accents: approximately #A99CFF.
- Glacier blue secondary accent: approximately #8EDDDD.
- Muted neutral text.
- Accessible semantic colors.

Light theme:
- Porcelain base: approximately #F4F6FC.
- Soft neutral surfaces.
- Clear dark foreground text.
- Subtle cool-tinted shadows.
- Restrained violet accents.
- Natural translucent lighting.

These are starting tokens; refine them using actual contrast and visual testing.

Avoid oversaturated gradients and excessive purple.

Create light and dark themes that each feel intentionally designed.

## 7. Material system

Implement reusable material variants.

### Liquid Navigation

Use for:

- Floating sidebar.
- Top navigation.
- Mobile navigation.
- Workspace switcher.
- Floating toolbars.

Provide:

- Background translucency.
- Controlled backdrop blur.
- Subtle saturation.
- Refined edge highlights.
- Layered shadows.
- Clear foreground contrast.

### Liquid Controls

Use for:

- Floating action buttons.
- Segmented controls.
- Filter controls.
- Theme selector.
- Search triggers.
- Compact toolbars.

Provide responsive press, hover and selection behavior.

### Frosted Overlay

Use for:

- Dropdown menus.
- Command palette.
- Dialogs.
- Popovers.
- Notification center.
- Context menus.

Ensure overlays remain readable regardless of underlying content.

### Solid Content

Use for:

- Data tables.
- Source code.
- Markdown documents.
- Chat content.
- Detailed forms.
- Long-form reading.
- Dense analytics.

Content surfaces must prioritize legibility.

### Ambient Canvas

Use restrained gradient lighting and spatial depth behind major application regions.

Avoid distracting background movement during focused work.

Implement the materials using reusable tokens and primitives rather than scattered component-specific effects.

## 8. Advanced glass rendering

Use progressive enhancement:

- CSS backdrop-filter.
- Controlled blur and saturation.
- Multi-layer transparent backgrounds.
- Subtle inset highlights.
- Realistic edge illumination.
- Soft elevation shadows.
- CSS masks where useful.
- Optional carefully bounded SVG distortion.
- Local pointer-responsive highlights on appropriate hero elements.

Do not falsely claim true physical refraction.

Avoid continuous full-screen distortion, expensive animation loops and excessive nested blur.

Do not use WebGL across the entire application.

If implementing a specialized WebGL or SVG optical effect, isolate it to a suitable marketing or showcase component, measure its performance and provide a lightweight fallback.

Support browsers without backdrop-filter.

Provide an explicit Reduce Transparency setting and respect prefers-reduced-transparency where supported.

Glass effects must degrade gracefully.

## 9. Typography and spacing

Use Geist or Inter for the application interface.

Use JetBrains Mono or a suitable licensed monospace font for code.

Self-host or bundle appropriately licensed fonts where practical.

Create a complete typography scale:

- Display headlines.
- Page titles.
- Section titles.
- Body text.
- Labels.
- Captions.
- Table typography.
- Monospace content.

Use intentional line heights and consistent spacing.

Avoid oversized dashboard headings and oversized cards that waste workspace.

Build a coherent spacing scale, radius scale, elevation scale and motion scale.

Use CSS variables and semantic design tokens.

All components must share these foundations.

## 10. Motion system

Create a premium interaction language using Motion or lightweight CSS where appropriate.

Implement:

- Spring-based component transitions.
- Shared-layout animations.
- Fluid segmented-control selection.
- Sidebar expansion and collapse.
- Navigation indicator transitions.
- Menu opening and closing.
- Dialog entrance and exit.
- Button hover and press feedback.
- Subtle glass highlight movement.
- Smooth tab switching.
- Animated notification appearance.
- Drag-and-drop feedback.
- Skeleton-to-content transitions.
- Smooth expandable panels.
- Responsive theme transitions.

Use roughly 120–250ms for routine microinteractions.

Allow longer spring transitions only when spatial movement benefits from them.

Animations must communicate cause and effect.

Avoid animating every element.

Avoid long entrance sequences that block interaction.

Never introduce scroll jumps or unnecessary layout shifts.

Respect prefers-reduced-motion.

## 11. Premium marketing landing page

Build an original, visually exceptional landing page.

Include:

- Floating Liquid Glass navigation bar.
- Beautiful original branding.
- Strong concise product headline.
- Product description.
- Registration and exploration actions.
- Actual interactive product preview or real screenshots.
- Layered workspace visual.
- Carefully designed ambient background.
- AI assistant showcase.
- Code review showcase.
- Project management showcase.
- Real-time collaboration showcase.
- Repository intelligence showcase.
- Knowledge base showcase.
- Architecture and security section.
- Professional footer.

Consider tasteful hero depth, parallax and scroll-based transitions.

Keep motion restrained on mobile.

Do not invent adoption statistics, customer testimonials, company partnerships or pricing functionality.

The landing page should impress immediately but remain fast and accessible.

## 12. Authentication and onboarding

Redesign every authentication screen:

- Login.
- Registration.
- Email verification.
- Forgot password.
- Reset password.
- Recovery states.

Use elegant translucent surfaces above a restrained ambient background.

Provide:

- Clearly labeled fields.
- Password visibility controls.
- Password guidance.
- Accessible validation.
- Loading states.
- Error recovery.
- Clear success states.

Design a guided onboarding experience:

1. Create workspace.
2. Create project.
3. Create first issue.
4. Connect repository where supported.
5. Explore AI features.

Offer an optional clearly labeled synthetic demo workspace if justified.

Do not modify secure session behavior.

## 13. Desktop workspace shell

Build a macOS-inspired professional application shell.

Include:

- Floating collapsible glass sidebar.
- Original branded workspace switcher.
- Grouped navigation.
- Smooth active-route indicator.
- Persistent sidebar preferences.
- Breadcrumbs.
- Floating contextual toolbar.
- Global command palette.
- Notification center.
- User profile menu.
- Theme controls.
- Contextual actions.

Navigation groups:

WORKSPACE
- Overview.
- My issues.
- Projects.
- Sprints.

INTELLIGENCE
- AI assistant.
- Code reviews.
- Repositories.
- Knowledge base.

COLLABORATION
- Messages.
- Notifications.
- Activity.

ADMINISTRATION
- Members.
- Workspace settings.
- Account settings.

Only expose routes and actions supported by current permissions and capabilities.

Where useful, create resizable workspace panels.

Maintain predictable browser navigation and deep linking.

## 14. Mobile application experience

Do not simply scale down the desktop application.

Create an intentional mobile experience inspired by modern iOS applications.

Include:

- Floating bottom navigation where appropriate.
- Responsive workspace drawer.
- Contextual action sheets.
- Touch-friendly segmented controls.
- Full-screen mobile dialogs when necessary.
- Sticky page actions.
- Responsive search.
- Practical chat composer.
- Mobile-friendly Kanban navigation.
- Collapsible code blocks.
- Accessible mobile data views.

Respect safe-area insets and dynamic viewport units.

Handle mobile virtual keyboards.

Do not let floating navigation obscure content.

Use comfortable touch targets.

Avoid conflicts with native browser gestures.

## 15. Engineering dashboard

Create a sophisticated dashboard with meaningful information hierarchy.

Include actual API-derived metrics:

- Active projects.
- Open issues.
- Assigned work.
- Completed work.
- Sprint progress.
- Review findings.
- Repository status.
- Recent activity.

Where supported, use real charts:

- Development activity.
- Issue distribution.
- Sprint completion.
- Code review severity.
- Team workload.

Design elegant chart tooltips and interactive legends.

Use subtle material depth and progressive information disclosure.

Do not create fake metrics or trend lines.

Provide meaningful empty states when insufficient data exists.

Make every dashboard component useful.

## 16. Projects and issues

Create a Linear-quality project and issue experience.

Include:

- Refined project overview.
- List and grid views.
- Search.
- Sorting.
- Filters.
- Status and priority controls.
- Assignee avatars.
- Labels.
- Project progress.
- Context menus.
- Floating contextual toolbar.
- Issue detail drawer.
- Markdown descriptions.
- Comments.
- Activity timeline.
- Archive and edit actions.
- Keyboard shortcuts.

Maintain existing API behavior, concurrency protection and optimistic rollback.

Use readable content surfaces rather than transparent data tables.

Support dense and comfortable viewing where appropriate.

## 17. Kanban and sprint management

Implement premium board interactions:

- Smooth drag-and-drop.
- Tactile card elevation.
- Clear drag previews.
- Animated drop indicators.
- Persistent ordering.
- Accurate issue counts.
- Quick issue creation.
- Collapsible columns.
- Filter toolbar.
- Backlog.
- Sprint planning.
- Sprint progress.
- Sprint completion.

Preserve server-side ordering and conflict handling.

Provide keyboard-accessible movement alternatives.

Keep large boards performant.

Support mobile horizontal board scrolling within the board region.

## 18. AI assistant

Create a visually outstanding AI developer workspace.

Include:

- Conversation sidebar.
- New conversation action.
- Searchable history where supported.
- Repository selector.
- Project selector.
- Knowledge context.
- Suggested prompts.
- Floating Liquid Glass composer.
- Auto-growing input.
- Keyboard submission.
- Progressive streaming.
- Stop generation.
- Retry.
- Recovery.
- Private saved request history.
- External processing consent.
- Source references.
- Markdown.
- Syntax-highlighted code blocks.
- Code language indicators.
- Copy code buttons.
- Expandable code blocks.
- Scroll-to-bottom control.
- Conversation management.
- Error states.

Use an elegant streaming animation without obstructing actual response text.

Preserve durable request identities, immutable keyed payloads, privacy boundaries and fresh consent requirements.

Clearly identify demo AI behavior.

Do not invent provider functionality.

## 19. AI code review

Create a premium split-pane code review workspace.

Include:

- Repository context.
- File selection.
- Source viewer.
- Review configuration.
- Review progress.
- Job state.
- Finding counts.
- Severity indicators.
- Finding filters.
- Finding details.
- File and line references.
- Highlighted code.
- Suggested fixes.
- Resolve and dismiss.
- Retry and cancellation.
- Review history.

Make the code viewer readable and professional.

Use selective glass for toolbars and controls rather than source-code backgrounds.

Preserve the existing asynchronous review lifecycle.

## 20. Repository intelligence

Create a developer-oriented repository browser.

Include:

- Connection cards.
- Repository metadata.
- Branch selector.
- File tree.
- Source viewer.
- Syntax highlighting.
- Breadcrumbs.
- Keyword search.
- Semantic search.
- Source references.
- Indexing status.
- Reindex controls.
- Sync information.
- Disconnect confirmation.
- Error recovery.

Use resizable panes where appropriate.

Do not fake indexing progress or GitHub capabilities.

The asynchronous indexing implementation remains a documented pending feature unless subsequent code already implements it.

## 21. Knowledge workspace

Create a refined document workspace inspired by modern writing applications.

Include:

- Document navigation.
- Search.
- Document editor.
- Markdown preview.
- Project associations.
- Author information.
- Revision history.
- Archive controls.
- Unsaved-change indicators.
- Responsive reading layout.

Use distraction-free solid content surfaces and translucent navigation.

Preserve immutable revision snapshots and tenant isolation.

## 22. Real-time collaboration

Create a sophisticated messaging workspace.

Include:

- Channel sidebar.
- Public and private channel icons.
- Unread badges.
- Persistent read indicators.
- Presence.
- Message history.
- Message composer.
- Timestamps.
- Member avatars.
- Reconnection indicator.
- Loading older messages.
- Accessible scrolling behavior.
- Mobile channel navigation.

Preserve permission enforcement and private-channel protections.

Do not expose unauthorized channel metadata.

Make message rendering efficient for long conversations.

## 23. Notifications and settings

Create a floating glass notification center.

Include:

- Unread count.
- Read and unread filters.
- Mark-as-read actions.
- Contextual deep links.
- Notification preferences.
- Connection indicators.
- Meaningful empty states.

Do not invent unimplemented notification event coverage.

Redesign account and workspace settings:

- Profile.
- Password.
- Sessions.
- Session revocation.
- Workspace details.
- Members.
- Roles.
- Invitations.
- Ownership.
- Privacy.
- Appearance.
- Theme.
- Reduced motion.
- Reduced transparency.

Use appropriate safe confirmation dialogs.

## 24. Component architecture

Create or adopt reusable accessible primitives.

Consider:

- Tailwind CSS.
- Radix primitives.
- shadcn/ui.
- Motion.
- Lucide React.
- Recharts.
- dnd-kit.
- TanStack Table.
- Shiki.

Retain existing TanStack Query and React architecture.

Verify dependency compatibility before installation.

Avoid installing multiple competing UI libraries.

Build shared components for:

- Liquid surfaces.
- Buttons.
- Inputs.
- Tooltips.
- Menus.
- Dialogs.
- Drawers.
- Popovers.
- Segmented controls.
- Tabs.
- Avatars.
- Badges.
- Toasts.
- Skeletons.
- Tables.
- Empty states.
- Error states.
- Charts.
- Code blocks.
- Floating toolbars.
- Navigation.

Document their variants, accessibility behavior and intended usage.

Do not duplicate design logic across pages.

## 25. Responsive verification

Verify actual browser rendering at:

- 320px.
- 360px.
- 390px.
- 430px.
- 768px.
- 1024px.
- 1280px.
- 1440px.
- 1920px.

Test portrait and landscape where relevant.

Verify:

- Navigation.
- Dialogs.
- Tables.
- Kanban.
- Chat.
- Assistant.
- Code viewer.
- Knowledge workspace.
- Authentication.
- Settings.

No unintended page-level horizontal overflow.

Handle long names, long text, large numbers and long code lines.

Verify mobile virtual keyboard behavior where supported.

## 26. Accessibility

Target WCAG 2.2 AA.

Glass effects must never make text difficult to read.

Verify:

- Text contrast.
- Control contrast.
- Visible focus.
- Keyboard navigation.
- Semantic landmarks.
- Accessible labels.
- Dialog focus management.
- Error announcements.
- Status announcements.
- Screen reader compatibility.
- Accessible drag alternatives.
- Reduced motion.
- Reduced transparency.
- High contrast behavior.
- Touch targets.

Use axe automated checks and manual keyboard testing.

Provide readable solid-surface fallbacks.

Do not sacrifice accessibility for visual appearance.

## 27. Performance requirements

Premium UI must feel fast.

Optimize:

- Backdrop filter complexity.
- Number of blurred layers.
- Animation rendering.
- Route-level code splitting.
- Font loading.
- Asset sizes.
- Bundle size.
- Rerenders.
- Query invalidation.
- Search debouncing.
- Large lists.
- Chart rendering.
- Streaming message updates.
- Layout stability.

Target smooth interactions near 60fps on ordinary hardware where practical.

Target Lighthouse performance and accessibility scores of 95 or higher on representative pages where achievable.

Target good Core Web Vitals.

Measure actual performance under documented conditions.

Use lower-cost effects on constrained devices when appropriate.

Do not fabricate benchmark results.

## 28. Mandatory visual inspection

A successful build is not proof of premium design.

Run the application in a real browser.

Capture and inspect screenshots after each redesigned page.

Inspect:

- Dark theme.
- Light theme.
- Desktop.
- Tablet.
- Mobile.
- Empty state.
- Populated state.
- Loading state.
- Error state.
- Dialogs.
- Dropdowns.
- Navigation.
- Focus states.
- Reduced-transparency mode.

Add visual regression coverage using Playwright.

Review screenshots before updating baselines.

Do not blindly approve visual differences.

Fix visible defects before committing a completed visual milestone.

Preserve sanitized screenshot evidence.

## 29. GitHub contributions and commit history

The current repository default branch is main.

PR #1 contains existing development history.

The owner reports that commits are not appearing on the personal contribution graph.

Inspect:

- Current branch.
- Default branch.
- PR state.
- Existing author attribution.
- Author email association where verifiable.

Preserve all legitimate existing author and co-author information.

Do not impersonate the owner.

Do not rewrite previous commits.

Do not fabricate timestamps.

Do not create empty or meaningless commits.

Create genuine independently reviewable development checkpoints.

Suggested checkpoints:

- Visual audit and design specification.
- Material tokens and theme architecture.
- Liquid Glass primitives.
- Motion primitives.
- Branding.
- Landing page.
- Authentication.
- Onboarding.
- Desktop navigation.
- Mobile navigation.
- Dashboard.
- Projects.
- Issue detail experience.
- Kanban.
- Sprint management.
- AI assistant.
- Code review.
- Repository intelligence.
- Knowledge workspace.
- Messaging.
- Notifications.
- Settings.
- Responsive corrections.
- Accessibility.
- Performance optimization.
- Visual regression testing.
- Documentation.

Commit only coherent actual work.

Push each verified checkpoint.

Prepare reviewed PRs for eventual history-preserving integration into main.

Do not automatically merge or modify the default branch.

The repository owner must approve merging.

## 30. Development efficiency and interruption recovery

Prioritize actual implementation.

Avoid repeated whole-repository scans.

Do not repeatedly read the entire master specification.

Use concise checkpoint documentation.

Maintain UI_UX_PROGRESS.md and RESUME_WORK.md with:

- Latest local commit.
- Latest pushed commit.
- Completed screens.
- Pending screens.
- Actual visual evidence.
- Test results.
- Current blockers.
- Exact continuation commands.
- Next implementation milestone.

Before starting a large task, ensure previous verified changes are committed.

If interrupted by usage limits, preserve the current working tree and latest verified pushed checkpoint.

Do not spend money or make paid AI API calls.

## 31. Final quality gate

Before declaring the Liquid Glass redesign complete:

- Inspect every application screen.
- Verify all existing functional workflows.
- Run the full backend regression suite.
- Run frontend unit tests.
- Run TypeScript checks.
- Run production build.
- Run existing Docker browser workflows.
- Add tests for redesigned interactions.
- Test both themes.
- Verify responsive layouts.
- Verify accessibility.
- Measure performance.
- Verify remote CI.
- Capture real product screenshots.
- Fix visual and functional regressions.

Produce:

- docs/UI_UX_AUDIT.md.
- docs/DESIGN_SYSTEM.md.
- docs/UI_UX_PROGRESS.md.
- docs/UI_UX_FINAL_REPORT.md.
- Sanitized before-and-after screenshots.
- Actual light and dark mode screenshots.
- Mobile screenshots.
- Visual regression evidence.
- Performance results.
- Accessibility results.
- Updated README product showcase.
- Updated FEATURE_MATRIX.md.
- Updated RESUME_WORK.md.

Retain original learning documentation and interview preparation requirements.

After the UI redesign is complete, resume outstanding backend and final acceptance requirements.

## 32. Final design standard

Do not treat the redesign as a simple glassmorphism theme.

The application must have:

- Exceptional visual consistency.
- Premium typography.
- Beautiful material layering.
- Fluid interactions.
- Distinctive original branding.
- Professional information architecture.
- Excellent desktop usability.
- Intentional mobile design.
- Reliable accessibility.
- Fast rendering.
- Genuine working functionality.

The owner will manually inspect the application.

Do not declare success merely because the code compiles.

Implement a genuinely polished, commercially credible, developer-focused web application.

Begin immediately with the actual visual audit, design tokens, Liquid Glass primitives and application shell.