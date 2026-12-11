# DevCollab Liquid progress

Baseline: cbfd33d (implementation e73405d). Work branch feature/devcollab-initial-platform; draft PR#1. The prior backend/assistant/private-channel/read-state functionality must remain intact. Original product requirements remain in SPEC.md; the current visual brief is LIQUID_GLASS_BRIEF.md.

## Verified foundation milestone

Implementation base cbfd33d; the new checkpoint is the commit introducing WorkspaceShell.tsx and Appearance.tsx (resolve with `git log -1 --format=%h -- frontend/src/WorkspaceShell.tsx`). Local/pushed checkpoint SHA and remote result are updated at the next milestone after push. Preserve uncommitted changes if interrupted.

Completed locally: visual audit; semantic light/dark/material/motion tokens; bundled licensed fonts; original mark/favicon/loader; preference bootstrap/provider; reduced transparency/motion; grouped floating desktop shell and persistent compact preference; native mobile dialog/dock; real notification popover/filters/read actions; profile menu; corrected board/channel landmarks; stable streaming controls; session-ended recovery feedback. Original APIs, consent and durable request identities are preserved.

Evidence:28 before screenshots,34 after route/theme/width captures, six shell interaction states and three reviewed component baselines. Latest34 captures: zero axe findings, zero page overflow, zero uncaught page errors. All nine requested widths checked on overview; this is not all-page responsive or WCAG certification. Real Chromium156 component baseline comparisons pass. Full91 backend tests(53.65s), ten frontend tests, production build and all14 Docker browser workflows(51.1s) pass.

Regression fixes: corrected hidden drawer selector duplication, light badge contrast,320px toolbar crowding and accessible input boundary contrast. Moved generation controls above a bounded answer and made them sticky; unique streaming fixtures prevent retrieval deduplication collapsing the cancellation window. Global session expiry can legitimately precede socket policy feedback; UI now explains session termination and the browser test also proves revoked API access. No provider timing or security policy was weakened. Initial missing snapshot baselines were reviewed, then compared successfully without blind updates.

Local diagnostics: overview LCP444ms/CLS0.02336, projects LCP536ms/CLS0.02334; one1440x900 headless Chromium156 sample per route on localhost/shared Cloud, no throttling. Raw conditions/results: assets/liquid/performance/shell-local.json. These are not Lighthouse, INP, field CWV,60fps or capacity claims. Current main JS116.06kB gzip, deferred knowledge54.52kB, CSS9.32kB (Vite reports kB; exact bytes in build output). Broader measured acceptance remains pending.

Authenticated checks use the real Docker frontend18080. Vite5174 is correctly rejected by the configured CSRF Origin policy; do not bypass it. A full regression was scheduled in the next existing registration window rather than resetting counters. No paid AI calls or data deletion.

Next milestone: original landing/product showcase and authentication/recovery, using real product captures and shared materials; then onboarding/dashboard and dedicated task workspaces. Commit/push each verified milestone before expanding scope. Remote CI for the foundation checkpoint must be checked after push.

## Remaining visual milestones

Landing/product showcase; all authentication and recovery states; guided onboarding; enriched actual-data dashboard; project/list/issue drawer; board/sprints; dedicated assistant/history/context/code controls; review split panes; repository/file workspace; knowledge editing/revisions; messaging/navigation; notification destinations/settings; all-screen light/dark/mobile/accessibility and measured performance. Do not substitute styled mock UI for real APIs or invent pending backend capabilities.

Required final report/acceptance remains unfinished. Reduced-transparency, focus, keyboard, all nine widths, every page/state and real performance must be verified. No complete-redesign claim.

## Local commands

- Existing preserved Docker stack: localhost18080, project devcollab-acceptance, synthetic mail/demo embeddings, migration130.
- Rebuild frontend on the trusted origin: `WEB_PORT=18080 docker compose -p devcollab-acceptance -f compose.yaml -f infrastructure/cloud-build.yaml build frontend`, then start frontend with the normal embedding-test/test-mail overlay and `up -d --no-deps --wait frontend`. Vite5174 is for public/static work only unless a separately configured isolated backend explicitly trusts it.
- Audit: `E2E_BASE_URL=http://localhost:18080 node frontend/scripts/visual-audit.mjs after` (root). Before phase seeds only synthetic API records; do not rerun it against production. Session/fixture state lives only in /tmp and may need recreation after environment replacement.
- Frontend: npm test; npm run build. Keep all14 existing browser workflows. Extend an existing fixture for shell interactions to avoid exceeding legitimate registration throttles.
- Apple URLs: all four requests blocked by managed403. Do not bypass policy or claim they were read. GitHub maps checked e73405d author/committer to sweetsantu05; preserve author history and never auto-merge main.

Visual comparison command (frontend cwd): `VISUAL_REGRESSION=1 TEST_MAIL_CAPTURE_DOCKER=1 TEST_COMPOSE_PROJECT=devcollab-acceptance TEST_VECTORS=1 E2E_BASE_URL=http://localhost:18080 CHROMIUM_PATH=/usr/bin/chromium npx --no-install playwright test e2e/search.spec.ts --workers=1`. Baselines are pinned to the recorded Linux/Chromium156 conditions; inspect differences before changing them. Do not update baselines automatically in CI.
