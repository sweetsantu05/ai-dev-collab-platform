# Visual systems without breaking product behavior

## Aurora shell decision

The [Aurora brief](../AURORA_DESIGN_BRIEF.md) treats the established shell as an interaction layer. We narrowed its desktop rail, grouped the same authorized routes by user intent, and enlarged its navigation type. Compact links have explicit accessible names because CSS can remove their visible text from the accessibility tree. An accent rail supplements the text, icon, and `aria-current`, so state is not conveyed by color alone.

Theme switching exposed a timing problem: a dashboard link's background animated while its foreground changed immediately. The intermediate colors could be hard to read. The background now changes with the text in the same frame, while border and press feedback still animate. This is a useful interview example of testing a transition state rather than only the settled light and dark screenshots. The [performance note](../FRONTEND_PERFORMANCE.md) separates build-size evidence from route and field timing.

Hosted axe then found the same class of problem in the active navigation link during a dark-theme switch. A 4.41:1 intermediate ratio failed even though settled light and dark screenshots looked correct. The navigation foreground and background now change together, and the existing browser axe assertion remains at the transition point. The push run passed while the PR run caught this timing-dependent state, which is why both exact-commit runs matter.

The next dashboard checkpoint uses the URL as the project form's open state. A direct overview link can therefore open the existing form without inventing a second create component. Closing or saving clears the query, and the first input receives focus. The server's project permission still decides whether a write succeeds; the overview shows the shortcut only where the existing project UI allows it. The assigned metric links to the already scoped My Work page, preserving the meaning of its count. This separates a faster journey from a new data or permission contract.

Repository deep links illustrate the other side of URL-driven state. A connection can disappear or become inaccessible after someone copies a link. The client keeps the server's denial authoritative, gives a generic error without disclosing the resource, and offers Retry or a return to the current user's connected list. Clearing only the repository parameter preserves unrelated URL state. Focusing the list label after return gives keyboard and screen-reader users a predictable place to continue.

Board movement has an existing status selector alongside drag. An emulated touch test can tap the selector, move an issue, reload, and verify the backend record without pretending that HTML drag works on every touch device. That test surfaced a semantic-token defect: the light warning color almost passed on the high-priority pill but missed WCAG AA at 4.44:1. A single token correction fixed the shared warning treatment. Keep the text priority label, and distinguish emulated taps from physical gesture testing in release claims.

A design token is a semantic contract: `surface` means opaque reading content, while `glass` belongs to navigation above it. Keeping these roles separate lets appearance change without turning source code or messages into translucent, low-contrast decoration. CSS feature enhancement starts from an opaque fallback; device/system preferences can explicitly restore it.

AppearanceProvider owns three validated device preferences and never stores authentication tokens. The small external bootstrap applies preferences before paint without relaxing script-src self. Licensed variable fonts are bundled rather than fetched from an unrelated CDN. Native popovers/dialogs provide top-layer placement and browser focus behavior; real Chromium tests are necessary because jsdom does not implement the whole interaction model.

WorkspaceShell composes existing data pages. Navigation and the notification center use the same scoped APIs/cache boundaries; styling cannot confer authorization. Private-channel event filters remain server-side. A5174 development preview correctly failed cookie refresh against a backend trusting18080; changing the visual testing origin was the proper correction, rather than weakening CSRF.

Streaming revealed a usability race: growing text moved controls before a user could activate them. Put generation controls before the answer, bound the answer region and preserve request/attempt identity. Distinct test passages also matter: retrieval deduplicates identical content, so repeated fixtures had shortened the demo response and made cancellation timing unreliable. No production provider delay was added.

Ask in interviews: Why isn't every card glass? How do you prove private data stayed private after a shell redesign? Why can't native overlay behavior be validated only in jsdom? What does a snapshot prove, and what still needs manual review? Why aren't one-machine LCP/CLS samples production performance guarantees? Follow the actual evidence in UI_UX_PROGRESS.md rather than claiming complete accessibility or commercial readiness.

## Public loading, CSP and packaging lessons

A public marketing page can render before an unknown session refresh completes; a protected workspace must still await the server decision. The gated real-refresh browser test exercises this distinction without stubbing successful authentication. React lazy boundaries defer private feature code, and a boundary inside the shell keeps navigation available during route loading.

An HTML image discovered after JavaScript and cookie recovery can become late LCP. A theme-aware root-only preload starts that real public resource sooner. Measure the result under stated conditions: our single mobile Lighthouse sample improved performance88→97; this does not prove field behavior or isolate causality.

Static source files with restrictive restored permissions can survive a successful Vite build but fail under unprivileged Nginx. Normalize only the generated public dist tree and verify HTTP success plus decoded image dimensions. Tiny Vite font inlining also conflicts with a self-only CSP; externalize assets instead of allowing arbitrary data fonts.

Interview exercise: explain why a successful build is insufficient to prove asset delivery, why a401 from anonymous refresh is expected, and why public render independence must never grant protected data access.

## Separating route code from shared data access

Read [App.tsx](../../frontend/src/App.tsx) and [workspaceData.ts](../../frontend/src/workspaceData.ts). Importing a shared query hook from the settings screen brought the settings component tree and styles into the entry module. A data-only module lets the settings screen load when its route is opened while keeping cache keys and abort signals intact. The static pending layout communicates the route wait without adding focus stops. [Frontend audit and build measurements](../PREMIUM_FRONTEND_AUDIT.md)

Exercise: inspect the build output, open profile settings from the public page and find the deferred request in Chromium Network. Explain how the workspace query can start independently, why CSS ownership matters, and why a lower entry size alone cannot prove a faster interaction.
