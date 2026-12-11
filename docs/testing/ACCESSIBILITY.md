# Accessibility and responsive evidence

frontend/e2e/search.spec.ts runs axe-core against the workspace overview and the open native command dialog. Those tested states returned no violations. The scenario exercises Ctrl+K, arrow/Enter selection, Escape, dark theme switching and workspace selection. It checks document overflow at widths 360, 390, 768, 1024, 1440 and 1920. These checks do not establish complete WCAG 2.2 conformance.

The palette uses the browser's modal dialog for focus containment and stores the previous active element for restoration. The search input declares its result list and active option. Native role selectors and keyboard tests verify actual behavior. Request cancellation and a 200ms debounce prevent stale result rendering while a new query is pending. Server responses supply only routes derived from authorized model identifiers.

Captured running states are docs/screenshots/workspace-dark-desktop.png and command-palette-mobile.png. They contain synthetic accounts/data. Manual inspection found no horizontal overflow or clipped dialog controls in those images. The fieldset border/spacing and dark error contrast were refined after inspecting earlier screenshots.

Remaining work includes all-page keyboard audits, screen-reader testing, drag interactions beyond the tested keyboard alternative, deeper form dirty-state handling and more contrast checks across populated/error states.
