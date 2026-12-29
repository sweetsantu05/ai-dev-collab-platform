# V1 release readiness report

## Zero-budget portfolio preparation

The [₹0 deployment guide](../deployment/ZERO_BUDGET_PORTFOLIO.md) proposes Cloudflare Pages static frontend plus same-origin REST Function proxy, a conditional Render Free FastAPI web process, and Neon Free PostgreSQL/pgvector. A synthetic verified guest gets a one-hour read-only session; public registration, password login, recovery, invitations, writes, paid AI, SMTP and external GitHub are disabled in the portfolio profile. The full Docker topology stays in source for local work. This profile has no dedicated RabbitMQ/Celery worker or scheduler; public guests cannot start jobs, and private-owner maintenance is local only.

This is a prepared candidate, **not a deployed demo**. There are no provider accounts or public URLs in this task. Published Cloudflare/Neon source limits were checked on 2026-12-29; Render's official Free page returned HTTP 403 from the Cloud environment, so its current Free terms and card requirement remain unverified. A card or billing prompt stops the plan. A real Pages→Render→Neon browser journey and persistent Free-tier operation remain acceptance gates.

Local portfolio checks passed: 210 backend tests at 91% coverage before the final sanitized-startup case, followed by focused 5/5; Ruff/mypy; 15 frontend tests; ordinary and portfolio Vite builds; Pages fixed-origin/cookie/cold-start proxy tests; a local synthetic seed twice; and a Chromium portfolio landing/signup smoke. No hosted provider was contacted. The corrected source checkpoint passed exact-SHA CI as recorded below.

Initial portfolio CI on `b4eee85` passed backend, frontend and hosted Windows, then stopped at the tracked-patch history scan before service integration. A synthetic test signing string was the sole generic-key finding. The test now constructs it at runtime and a narrow exact-line allowance covers its already-pushed historical diff; the pinned full-history scan passes locally. The corrected SHA needs its own hosted integration result.

The corrected source SHA `cc35a43bea669f03d0c7af3620f06f301fa03163` passed exact-SHA push run `52469605213` and PR run `52469611366`. Each completed backend, frontend, hosted Windows native and Docker integration, including the tracked-patch history scan. Public-provider setup and the live browser journey remain unverified.

This is a development-branch acceptance report, not a production release or a request to merge. The proposed code remains on draft PR #6, stacked on draft PR #5. PRs #2–#4 are also stacked and open; `main` has not changed. The requirements baseline is `SPEC.md`; the [plan](V1_RELEASE_PLAN.md), [feature matrix](../FEATURE_MATRIX.md), [checklist](../RELEASE_CHECKLIST.md) and [progress log](../DEVELOPMENT_PROGRESS.md) retain detailed history.

The [operational runbook](V1_OPERATIONAL_RUNBOOK.md) describes a future staging rehearsal and explicit stop conditions. It has not been executed against production infrastructure.

## Verified on the release branch

The PR-analysis head `75f7a7f4c748a9e16eee9380dd23c301821107d8` passed exact-SHA push run `52261450435` and PR run `52261458761`: backend, frontend, Windows native runner and Docker integration jobs all succeeded. A fresh Linux Cloud checkout of that SHA passed 202 backend tests at 91% application coverage, 13 frontend tests, Ruff, mypy, production build and all 16 isolated Chromium journeys. Chromium used synthetic mail and deterministic test vectors. The Windows result is a hosted runner check, not a test of the owner's laptop.

An isolated PostgreSQL custom-format dump restored into a separate disposable database with matching counts, migration head and vector extension. A private in-memory SMTP service with an ephemeral local CA exercised the real Celery worker: a synthetic verification message was accepted over verified STARTTLS, and a synthetic temporary rejection was retried successfully. No message went to an external mail server. Python dependency audit and production npm audit reported no known vulnerabilities for the installed lockfile versions on this date. Exact-SHA CI also passed its pinned secret-history scan. These scans are time-sensitive and do not establish that built container images are vulnerability-free.

Commit `27b891689c1670f06739ab0122d1662dcc473107` adds a scoped workspace-notification revision/visible-total/unread socket. Its final local backend suite passed 206/206 at 91% app coverage, with Ruff/mypy and 13 frontend unit tests/build passing. The modified two-browser collaboration journey passed 1/1 on a fresh PostgreSQL stack, including an issue-assignment notice appearing while the recipient was on Overview. After the visible-total frame correction and frontend image rebuild, the full isolated Docker Chromium suite passed 16/16, including that collaboration workflow. Exact-SHA push run `52332422575` and PR run `52332433192` both passed backend, frontend, hosted Windows native and Docker integration. The owner's physical Windows laptop remains untested.

Isolated PostgreSQL checks passed failed/stale migration readiness, pool saturation with sanitized 503 and recovery, connection-refusal recovery, and real worker SIGKILL with broker redispatch and fenced completion. Prometheus authenticated scrape/configuration and Grafana dashboard provisioning passed. Grafana datasource health returned an upstream 403 in this managed Cloud, so the full monitoring acceptance check did not pass.

The [bounded load sample](../testing/RELEASE_ACCEPTANCE.md#postgresql-v1-api-timing-sample) measures a 120-issue project through the current development API. It is a local lab baseline, not a capacity limit or SLO.

## Gate disposition

| Gate | Current disposition | Required next evidence |
|---|---|---|
| Tenant authorization, account/session lifecycle, core work and migrations | Implemented; tested paths pass | Broader role and failure-state matrix, independent security review |
| Transactional email | Encrypted SQL outbox, TLS worker and bounded retry verified with synthetic transport | Approved staging SMTP, recipient mailbox, token expiry, bounce/rotation and operator response |
| PR intelligence | Bounded, cited, read-only demo/consent path passes API and browser tests | Authorized live private PR and model quality evaluation; complete diff review remains human work |
| Notification center | Persistent events, recipient-scoped inbox and new live revision signal pass focused API/browser checks | Exact-SHA integration and representative connection/resource load for the live signal |
| Backup and worker recovery | Isolated same-service restore, actual worker death/redispatch and database recovery tests pass | Encrypted off-host/PITR rehearsal with target RPO/RTO and broader worker failure matrix |
| Supply chain and threat review | Locked dependency audits and history scan pass; threat boundaries documented | Container image scan, current advisory review, external penetration/security assessment |
| Accessibility and performance | Automated Chromium/axe samples and bounded API timing exist | Manual assistive-technology QA, cross-browser/physical-device checks and representative production load |
| Production operations | Configuration/runbooks and partial local monitoring check exist | HTTPS/staging deployment, Grafana datasource health, monitored alert delivery, secret rotation and rollback rehearsal |

## Consolidation plan

Keep the review stack intact: PR #2 (`premium-frontend-v2`) targets `main`; #3 (`advanced-ai-intelligence`) targets #2; #4 (`external-integrations`) targets #3; #5 (`developer-experience`) targets #4; #6 (`v1-release-readiness`) targets #5. Review and merge only after explicit owner approval, from the base upward. After each base merges, update the next PR base without rewriting or discarding commits, resolve any conflicts, and obtain exact-head CI again. Keep #6 draft while the acceptance gaps above remain. Do not tag or announce a production release from this report.
