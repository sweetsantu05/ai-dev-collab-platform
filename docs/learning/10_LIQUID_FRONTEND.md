# Visual systems without breaking product behavior

A design token is a semantic contract: `surface` means opaque reading content, while `glass` belongs to navigation above it. Keeping these roles separate lets appearance change without turning source code or messages into translucent, low-contrast decoration. CSS feature enhancement starts from an opaque fallback; device/system preferences can explicitly restore it.

AppearanceProvider owns three validated device preferences and never stores authentication tokens. The small external bootstrap applies preferences before paint without relaxing script-src self. Licensed variable fonts are bundled rather than fetched from an unrelated CDN. Native popovers/dialogs provide top-layer placement and browser focus behavior; real Chromium tests are necessary because jsdom does not implement the whole interaction model.

WorkspaceShell composes existing data pages. Navigation and the notification center use the same scoped APIs/cache boundaries; styling cannot confer authorization. Private-channel event filters remain server-side. A5174 development preview correctly failed cookie refresh against a backend trusting18080; changing the visual testing origin was the proper correction, rather than weakening CSRF.

Streaming revealed a usability race: growing text moved controls before a user could activate them. Put generation controls before the answer, bound the answer region and preserve request/attempt identity. Distinct test passages also matter: retrieval deduplicates identical content, so repeated fixtures had shortened the demo response and made cancellation timing unreliable. No production provider delay was added.

Ask in interviews: Why isn't every card glass? How do you prove private data stayed private after a shell redesign? Why can't native overlay behavior be validated only in jsdom? What does a snapshot prove, and what still needs manual review? Why aren't one-machine LCP/CLS samples production performance guarantees? Follow the actual evidence in UI_UX_PROGRESS.md rather than claiming complete accessibility or commercial readiness.
