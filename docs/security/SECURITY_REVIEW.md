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

## Outstanding release risks

Real recovery/verification mail delivery is absent; private local capture is only a development/test facility. OAuth is absent; live private GitHub and paid AI remain unverified. External service availability, retention policies, credential rotation and abuse monitoring require an operator. Database roles currently follow a shared-schema application isolation model, without PostgreSQL row-level security. Full load, accessibility, penetration, restore and OS-killed-worker testing are incomplete. Grafana datasource queries in this managed Cloud received upstream 403 while scrape/config/provisioning checks passed.

Never publish `.env`, mail capture files, raw authorization headers, database dumps or provider bodies in issues/artifacts. Report vulnerabilities privately to the repository owner through GitHub's private security reporting if enabled; otherwise contact the owner privately before disclosing exploit details.
