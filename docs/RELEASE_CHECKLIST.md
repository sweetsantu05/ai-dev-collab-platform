# Release checklist

The [₹0 portfolio candidate](deployment/ZERO_BUDGET_PORTFOLIO.md) is separate from production release acceptance. It adds a read-only synthetic guest, same-origin Pages REST proxy and conditional Render/Neon instructions while keeping local Docker features. No provider account or public URL exists in this checkpoint. Cloudflare Pages/Workers and Neon Free limits were checked against their published source; Render Free terms/card requirement were blocked by HTTP 403 and must be checked on the official signup path before any resource is created. Do not treat a future portfolio URL as production readiness.

The proposed Phase 5 branch is `feature/v1-release-readiness`, reviewed in draft PR #6 on top of `feature/developer-experience`. Its PR-analysis SHA `75f7a7f4c748a9e16eee9380dd23c301821107d8` passed both exact-SHA hosted workflows (push `52261450435`, PR `52261458761`) including backend, frontend, Windows native runner and Docker integration. Local Linux Cloud passed 202 backend tests at 91% coverage, 13 frontend tests/build and 16/16 isolated Chromium workflows on that SHA. The follow-up notice socket, SMTP worker rehearsal, restore and timing evidence are recorded in the [v1 release report](release/V1_RELEASE_REPORT.md). That follow-up SHA `27b891689c1670f06739ab0122d1662dcc473107` passed exact-SHA push `52332422575` and PR `52332433192` runs, including all four hosted jobs. The stack remains draft and unmerged.

PR #1 was merged into `main` at `0bf099eea3d1d19109822e7adf9580ee2f7b140f`; its push Actions run `51338858648` passed. The new frontend v2 branch is a separate review surface. Record each proposed SHA and its Actions run; an earlier run is historical evidence. [Merged PR #1](https://github.com/sweetsantu05/ai-dev-collab-platform/pull/1) and the [Phase 1 audit](testing/PREMIUM_FRONTEND_V2_AUDIT.md) provide the baseline.

| Gate | Current evidence and remaining work |
|---|---|
| Backend, frontend and integration CI | The Phase 5 `27b8916` push and PR runs passed; use the [current draft PR checks](https://github.com/sweetsantu05/ai-dev-collab-platform/pull/6/checks) for any newer proposed SHA. Historical `75f7a7f` and Phase 4 results remain scoped to their own revisions. |
| Browser and accessibility | Collaboration transfer and revocation, project repository lifecycle, and the 390 px repository panel passed Chromium. [Release acceptance](testing/RELEASE_ACCEPTANCE.md) contains the broader historical width and theme sweep. Assistive technology and additional interaction-state coverage remain open. |
| Functional requirements | Manager recovery, direct project repository associations, project-scoped assistant retrieval, bounded incremental indexing and a live workspace notice signal are implemented. Broader role/event coverage and representative notice-connection load remain open; see the [specification audit](SPEC_AUDIT.md). |
| Data integrity and isolation | PostgreSQL verified concurrent manager recovery, revoked writers, stale and failed migrations, pool exhaustion and temporary connection refusal. Hosted integration also checks workers, vectors and isolated restore on the proposed revision. |
| Performance | [Release acceptance](testing/RELEASE_ACCEPTANCE.md) records issue-page and analytics samples for a 120-issue project. PostgreSQL query plans, CPU-limited tests, production traffic and WebSocket scale remain open. |
| Deployment | Local smoke tests cover staging the correct Alembic revision, readiness and connection recovery. Rehearse on the intended Windows host and production infrastructure. Keep earlier images and a tested backup for rollback. |
| Portfolio demonstration | Seeding twice preserved the fixture counts. The [eight-minute walkthrough](DEMO_WALKTHROUGH.md) and [learning handbook](learning/00_START_HERE.md) link to current workflows and synthetic screenshots. |

## Unreleased changes

Theme changes now apply matched foreground and background colors to shared buttons. My Work shows workspace-scoped assignments with status filtering and direct links to issues. Review completion and failure notices link to existing reviews when the destination is still available to the recipient. Windows setup documents fast-forward updates, health checks, and Python and npm module entry points. The new checkpoints add work notifications, fenced indexing jobs, engineering analytics, scoped exports, manager audit and diagnostics, and an idempotent synthetic demo. See the feature matrix for the remaining requirements.

## External acceptance

| Integration | Prerequisites and owner verification |
|---|---|
| Live private GitHub | Use a dedicated read-only integration credential and an explicit test-repository allowlist. Follow the [GitHub integration setup](security/GITHUB_INTEGRATION.md), connect the authorized repo, exercise sync and indexing, revoke access, then confirm the failure is visible and the prior snapshot is preserved. The Phase 3 GitHub OAuth identity-link flow has mocked coverage; live provider acceptance remains open and does not grant repository access. |
| Identity federation and email | GitHub identity linking has mocked coverage. The transactional SMTP outbox has synthetic transport tests; live delivery requires provider configuration and isolated test identities. Synthetic mail capture verifies application flows. Before live acceptance, verify email ownership, delivery and link expiry with an approved test inbox. |
| Live model and embedding adapters | Configure an approved provider and model in a staging environment. Verify explicit consent, model and tenant separation, timeouts and provider failure bounds using non-sensitive fixtures. The regression suite uses deterministic providers or mocks. |
| Production operations | Supply staging DNS/TLS, alert destinations, off-host backup storage and representative traffic. Rehearse restore and rollback before production rollout. |

The portfolio and production release decisions use different evidence. Keep the PR in draft while the agreed merge gates are open. See the [feature matrix](FEATURE_MATRIX.md) and [latest checkpoint](RESUME_WORK.md).

## Phase 4 developer experience gate

The development branch is `feature/developer-experience`, stacked on unmerged Phase 3 `feature/external-integrations` in [draft PR #5](https://github.com/sweetsantu05/ai-dev-collab-platform/pull/5). Do not merge it into main before its base is resolved and acceptance is reviewed. Linux Cloud checks: 192 backend tests passed with 91% coverage; Ruff and mypy passed; 13 frontend tests and build passed. Native start/migration/backup and full Docker health/worker smokes passed on synthetic data. An earlier isolated browser sweep passed 15/16; the last registration hit the existing per-IP 429 after prior focused runs, and that workflow passed separately. A fresh full browser sweep and the current exact-SHA hosted runs remain to be checked. The first Windows CI attempt at `19b8200` failed before execution on a setup-node pin typo; the correction is pushed. No result on the user's physical Windows laptop is claimed. Live external provider, off-host restore and production load/security acceptance remain open.

A fresh isolated Linux Cloud browser suite has now passed 16/16 Playwright workflows in 3.0 minutes with deterministic vectors and synthetic mail. The prior shared-stack 429 did not recur. Windows smoke remains pending after fixing interpreter selection: the runner's `py.exe -3` chose Python 3.15 even though setup-python installed 3.12 on PATH.

The hosted Windows native smoke passed on `5754e2623e355c78f314a4d143b73aab14c49d23` (push run `52209121857`), covering the defined PowerShell and SQLite lifecycle on a GitHub runner. The physical developer laptop remains unverified. Keep draft PR #5 open until its final exact-SHA backend, frontend and integration checks and the stacked Phase 3 dependency are reviewed.

## Phase 5 transactional mail checkpoint

Revision 230 adds encrypted outbox state for verification, reset and invitation mail. The API and worker share a stable signing key; Celery beat reconciles queued/stale rows, TLS is mandatory and attempts are bounded. Synthetic transport tests cover encryption, token single use, cancellation, retry/redaction and retention. Local Linux checks: 197 backend tests at 90% app coverage, Ruff/mypy, 13 frontend tests/build, SQLite migration roundtrip and Compose parse pass. Live SMTP, hosted exact-SHA integration and owner-operated production secrets remain open; no release tag or public deployment is authorized.
