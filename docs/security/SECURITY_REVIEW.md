# Security review — development checkpoint

This is a scoped engineering review, not a penetration-test certification. See FEATURE_MATRIX.md for incomplete acceptance and DEVELOPMENT_PROGRESS.md for executed checks.

## Boundaries implemented

- `auth.authenticated` validates JWT issuer/audience/expiry and a live database session. Refresh tokens are hashed, rotated once and replay revokes the session. Password changes/reset revoke existing sessions. Cookies are HttpOnly, SameSite and Secure in production; cookie endpoints require the configured Origin.
- `require_member`, `project_access`, `scoped` and `thread_for` apply server-side workspace, parent and conversation-owner checks. A valid UUID is not authorization. Tests substitute both foreign workspaces and foreign nested resources.
- `http_security.BodyLimitMiddleware` counts actual bytes, including chunked requests, before parsing a maximum 2 MiB body. Validation responses omit submitted values; database errors use safe messages and engine parameter logging is disabled. API responses use no-store. Nginx adds CSP, frame protection and bounded requests. Both API and proxy access logs omit query strings.
- External AI processing requires configured credentials and per-request consent. Secret-pattern filtering is defense in depth, not a guarantee that all confidential data can be detected. Provider results are untrusted: review schemas, evidence locations, dimensions, finite vector values and response sizes are checked.
- Tools cannot execute shell/code or arbitrary URLs. A user-private preview expires, and issue creation requires separate explicit confirmation plus an atomic version claim. Repeated confirmation returns the same issue.
- GitHub configured credentials have a dedicated variable and explicit repository allowlist. HMAC webhooks validate original bytes and delivery identities; payloads are not persisted. See GITHUB_INTEGRATION.md.

## Executed review evidence

Backend coverage and negative authorization tests, PostgreSQL concurrency smokes, deterministic browser workflows and dependency audits are recorded in the progress log. Python audit covered 67 installed distributions; npm audit covered production dependencies. Both reported no known vulnerabilities at the checkpoint. Gitleaks redacted patch-history scan passed. Bandit reported one LOW B105 false positive for `token_type: bearer`; there were no high/medium findings. Scan databases and results age over time.

## Phase 5 focused boundary review

| Boundary checked | Evidence on this branch | Residual risk |
|---|---|---|
| New notice WebSocket | First-frame bearer, per-snapshot live session/member/private-event predicates, bounded control frames and recipient-only revision/count. Focused tests cover foreign tenant, revoked member, malformed frame, duplicate event and read transition; two-browser assignment signal passes. | A connected browser adds a SQL aggregate every five seconds; representative population load is unmeasured. |
| Transactional mail | Challenge digest, encrypted outbox, stable key requirement, TLS verification, no token in URL and generic worker error. Isolated real Celery/STARTTLS fixture delivered and retried a synthetic message. | Recipient/status metadata is retained until terminal cleanup; SMTP may duplicate after a crash, and live provider/rotation acceptance remains open. |
| PR analysis | Existing connected-repository permission checks, bounded excerpts, explicit external consent, likely-secret scan, numeric source mapping and exact changed-line review evidence. Synthetic tenant/consent/secret/citation tests and repository browser flow pass. | Secret matching is heuristic and a numbered citation does not prove semantic support; live model/private PR quality is unverified. |
| Supply chain | Locked Python audit and production npm audit found no known vulnerabilities on 2026-12-28; `27b8916` passed hosted dependency and pinned history checks in both exact-SHA workflows. | Container images have no recorded vulnerability scan. Results can change with advisory feeds. |

This is a source-and-test review of the changed boundaries, not an independent penetration assessment or complete release security sign-off. Use the [threat model](THREAT_MODEL.md) and [v1 report](../release/V1_RELEASE_REPORT.md) to track the remaining work.

## Outstanding release risks

Transactional recovery/verification/invitation mail now has an encrypted outbox. A real Celery worker passed a synthetic STARTTLS delivery and retry against an isolated local fixture; live SMTP, bounce handling and operator credential rotation remain unverified. GitHub identity linking and read credentials have mocked coverage, but live private GitHub and paid AI remain unverified. The PR draft endpoint rejects unsupported citations and likely secrets before external calls, while source-support accuracy still requires human review. The new notice socket rechecks session, membership and visibility on each bounded poll. Database roles currently follow a shared-schema application isolation model, without PostgreSQL row-level security. A same-service isolated PostgreSQL restore passed; encrypted off-host/PITR, representative load, assistive-technology and penetration acceptance remain open. A dedicated worker SIGKILL recovery has historical test evidence, but a broader failure matrix is incomplete. Grafana datasource queries in this managed Cloud received upstream 403 while scrape/config/provisioning checks passed.

Never publish `.env`, mail capture files, raw authorization headers, database dumps or provider bodies in issues/artifacts. Report vulnerabilities privately to the repository owner through GitHub's private security reporting if enabled; otherwise contact the owner privately before disclosing exploit details.
