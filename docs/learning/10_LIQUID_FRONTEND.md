# Visual systems without breaking product behavior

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
