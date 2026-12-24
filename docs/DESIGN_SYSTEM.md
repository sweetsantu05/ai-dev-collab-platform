# DevCollab Liquid design system

The visual brief is preserved in LIQUID_GLASS_BRIEF.md. This is an evolving implementation guide, not a claim that every screen has been redesigned.

## Foundations

`frontend/src/styles/tokens.css` owns semantic light/dark colors, spacing(4–48px), radii(8/14/20/26px), elevation, typography and140/220ms motion. Geist Variable and JetBrains Mono Variable are bundled via Fontsource; OFL licenses are retained under docs/licenses. The custom geometric mark and favicon share one shape language. No external font runtime requests are required.

Aurora adds `--surface-raised` for selected navigation, `--radius-control`, `--duration-press`, `--focus-ring`, and shell layer tokens. The 232px rail groups the current routes into Workspace, Engineering, Collaboration, and Insights & team. Compact links carry explicit accessible names; the active rail supplements the existing text and `aria-current`. Dashboard secondary-link backgrounds change with the theme in the same frame as their foreground, avoiding a brief contrast mismatch. See [Aurora direction](AURORA_DESIGN_BRIEF.md).

At 1100 px and below, the expanded rail scales between 188 and 220 px; at 900 px and below the shell uses 12 px padding. The compact rail remains 84 px, and the mobile dock replaces the rail below 768 px. Keep navigation text visible in the expanded state.

The light `--warning` token is `#895514` after the 390px board audit exposed insufficient contrast on the high-priority pill. The priority label remains explicit text, so the status is not conveyed by color alone.

Premium frontend v2 keeps disabled controls opaque, using `--muted` on `--surface-alt` and a separate accent-soft treatment for disabled primary actions. Disabled reasons are visible next to capability-gated controls and can be attached with `aria-describedby`; the repository embedding action is the first example. Native `disabled` behavior is preserved.

The issue editor uses named fieldsets for common workflow choices and secondary planning metadata. At compact widths the workflow pair stays visible together; below 360 px planning fields take a full row each to fit native date inputs. The underlying versioned form retains every field and its existing save behavior.

Color roles: porcelain/obsidian canvas; solid white/graphite content; violet actions and selection; glacier secondary accent; explicit readable success/warning/danger tokens. Primary buttons use a separate foreground token per theme. Body14px/1.55; labels13px; captions12px; eyebrow10px; page titles24–28px; section titles18px. Marketing display typography will be a separate scale.

## Material roles

- `liquid-navigation`: sidebar, mobile dock and topbar. One controlled20px blur layer, subtle saturation, edge highlight and elevation; an opaque nav-solid fallback exists before feature enhancement.
- `liquid-control`: compact appearance/control surfaces. No nested backdrop blur in the navigation layer.
- `frosted-overlay`: readable near-opaque native popovers/dialogs with16px enhancement. Native top-layer placement avoids stacking-context conflicts.
- `solid-content`/panel: data, forms, messages, Markdown and source code. Content is never transparent.
- Ambient canvas: two static low-opacity radial lights. No continuous full-screen animation, WebGL or distortion.

AppearanceProvider validates/persists device preferences and updates document tokens. Reduce Transparency selects opaque materials; the system media preference is also respected. Reduce Motion disables transitions/animations, and the OS reduced-motion preference always wins. Forced-colors styles retain visible boundaries. External appearance-init.js avoids a theme flash without weakening script-src self CSP. Light is the compatible initial default; both themes are intentionally tokenized.

## Shared behavior

Buttons use140ms hover/press feedback. Native popovers support light-dismiss/Escape; the mobile navigation uses a native modal dialog for focus containment/return. Expanded/compact sidebar preference persists. The mobile dock reserves safe-area/content clearance. Command palette and all existing keyboard/data behavior are preserved. Shell links point to implemented routes; sprint planning remains project-scoped.

Existing Brand/Loading/ErrorNotice/Form primitives retain their behavioral contracts. Tabs/segmented controls expose current/pressed state; fields retain labels and busy/validation behavior. Board headings and channel navigation landmarks were corrected after the baseline audit. Further dedicated page layouts, motion transitions, code controls and reading ergonomics remain pending, tracked in UI_UX_PROGRESS.md.

Native support and CSS fallbacks must be exercised in browser tests. The project does not claim WCAG conformance,60fps,95 Lighthouse scores or Core Web Vitals targets without measured evidence.

Authenticated route and workspace loading use `WorkspacePending`. A single status announces the wait. Solid placeholder blocks use the existing surface, border, spacing and radius tokens and carry no animation. The lighter `Loading` status remains suitable for in-panel operations. Skip links target a focusable main landmark in the public and authenticated layouts.
