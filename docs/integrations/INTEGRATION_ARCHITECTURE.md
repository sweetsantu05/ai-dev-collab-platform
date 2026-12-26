# External integration architecture — Phase 3 audit

This audit starts from verified Phase 2 head `8c5165afc9b96dd2c9456dc3aec495140608270d`. Phase 1 PR #2 and Phase 2 PR #3 are draft and unmerged; `feature/external-integrations` is stacked on Phase 2. The existing configured GitHub credential is a single server credential, **not** a user OAuth connection or a GitHub App installation. Synthetic tests do not prove live private access or mail delivery.

## Existing data and trust boundaries

```mermaid
flowchart LR
  UI[React workspace] --> API[FastAPI]
  API --> Auth[User, membership and project checks]
  Auth --> SQL[(PostgreSQL: connections, snapshots, jobs, notices)]
  API --> GH[Fixed api.github.com read endpoint]
  GH --> API
  Webhook[GitHub webhook] --> HMAC[Raw-body HMAC verification]
  HMAC --> SQL
  SQL --> Beat[Celery beat reconciliation]
  Beat --> Broker[RabbitMQ]
  Broker --> Worker[Celery index worker]
  Worker --> GH
  Worker --> SQL
  SQL --> Inbox[Scoped in-app and WebSocket notices]
  Capture[Development-only mail capture] --- API
```

The browser receives neither the configured GitHub token nor the webhook secret. `github_routes.github` constructs a fixed GitHub API destination, disables redirects, bounds responses/time and uses a token only for allowlisted slugs. `Connection` stores a workspace-scoped JSON snapshot; `WebhookDelivery` stores delivery identity and digest, not raw payload. Workspace membership gates listing; write-capable members can connect public/fixture repositories, while only owners/admins can connect the configured mode. Existing project associations and issue-to-commit/PR references remain server-scoped.

`repository_jobs.IndexJob` persists request keys, one active job per repository, attempts, leases and dispatch timing. Worker claim and publication are fenced and beat can redispatch an abandoned job. Indexing reads immutable source blobs but currently downloads every eligible blob for a new commit and `retrieval.index_snapshot` rebuilds derived chunks. A failed read preserves the prior snapshot. `collab.record_activity` creates workspace events and recipient notices in the caller's transaction, checks current membership/preferences and private-channel grants, and the inbox rechecks visibility. WebSocket activity is an in-app signal; there is no email outbox.

## Capability map

| Area | Implemented and tested foundation | Phase 3 gap |
|---|---|---|
| GitHub authorization | Public/fixture browsing and one deployment-supplied, read-only allowlisted token; manager-only configured connection | User identity linking or installation authorization, state/PKCE/callback, scoped credential lifecycle, repository discovery under that authorization |
| Repository management | Connect/list/detail/sync/disconnect, bounded branch/commit/PR snapshot, project associations, source links | Authorized discovery/search, branch selection for connection, richer metadata and per-connection status/permission expiry |
| Indexing | Durable fenced jobs, rechecks requester/repository access, bounded 25-file source read, current commit marker, derived chunks/vectors | File-level change/rename/delete detection, unchanged-vector retention, larger bounded pagination and force-push fallback |
| Webhooks | Raw-body HMAC-SHA256, 1 MB cap, connection slug check, delivery ID and digest uniqueness, `sync_required` marker | Event-specific validation, durable processing state and worker/retry diagnostics, out-of-order handling, current authorization recheck at processing |
| PR and commit data | Bounded snapshot metadata, PR changed-file API and issue references | Dedicated filtered PR view, evidence-bound AI summaries/test drafts, commit change summaries and deduplicated activity |
| Mail | Single-use hashed verification/reset challenges, development capture, verified-email invitation acceptance | SMTP/template provider, trusted link construction, durable outbox, retry/recovery, invitation and security mail |
| Notifications | Transactional in-app events, scoped inbox/unread/read, workspace preference, authorized issue/sprint/repository/review destinations | Per-channel preferences, email delivery policy/status, delayed recipient eligibility and integration failure diagnostics |
| UI/operations | Premium repository panel, integration-status flag, job status, protected metrics | Account/installation and mail settings, actionable reconnect/expiry state, integration metrics and alert evidence |

## Implementation sequence and schema needs

1. Verify current official GitHub OAuth and GitHub App contracts before implementing a flow. Keep identity linking separate from workspace repository grants. Use one-time, expiring state and only preapproved redirect URIs. Mock the provider in contract tests; no live account is required.
2. Add scoped identity/installation and credential records with an externally supplied encryption key, key version, expiry/revocation metadata and no plaintext API fields. Keep the existing server token mode during migration. A workspace connection must reference an authorized grant and recheck it before reads or indexing.
3. Add repository discovery and branch selection with bounded pages and clear manager/member permissions. Retain fixture mode and existing project/issue links.
4. Add file/commit manifest data to the durable indexing publication transaction. Compare immutable blob IDs, retain unchanged chunks/vectors, remove deleted paths and use a bounded full rebuild on incompatible or force-pushed history. Never execute repository content.
5. Add durable webhook event states and fenced async processing. A signed receipt should commit before acknowledgement; worker retries must be bounded and authorization must be checked again. Preserve delivery uniqueness.
6. Add PR/commit synchronization and evidence-linked AI workflows using Phase 2 consent, citation and controlled-preview contracts. Never perform autonomous GitHub writes.
7. Add a transactional email outbox, provider abstraction and plain-text/HTML templates. SMTP acceptance is not proof of inbox delivery; no real mail is sent until configured and authorized. Recheck invitation/recipient eligibility before delayed sending.
8. Extend scoped settings, metrics, security tests and optional live acceptance guides. Keep deterministic fixtures distinct from external verification.

## External prerequisites and verification

Live acceptance needs an approved GitHub OAuth App or GitHub App, test account/installations and repositories, approved callback/webhook URLs, an encryption key provisioned separately from backups, SMTP test credentials/inbox, trusted application URL and explicit authorization for any external calls. Phase 2 live AI evaluation separately requires provider credentials and spending authorization. No unrelated account, private repository, paid AI service or real recipient is needed for contract implementation.

Baseline source: `backend/app/github_routes.py`, `repository_jobs.py`, `auth.py`, `collab.py`, `collab_socket.py`, `retrieval.py`; migrations 050/080/150/170/190; `frontend/src/GitHubPanel.tsx` and `WorkReferences.tsx`; `docs/security/GITHUB_INTEGRATION.md`. Existing focused tests are `test_github_routes.py`, `test_github_integration.py`, `test_repository_jobs.py`, `test_identity.py` and `test_work_notifications.py`. This audit is a source inventory, not a live integration claim.

The first audit commit exposed one secret-scan false positive: its checklist sentence about encryption key *metadata* was matched by the `generic-api-key` rule. `.gitleaks.toml` extends the default rules and excludes only that exact benign sentence from that one rule. CI pins Gitleaks v8.24.3, whose rule-specific `[[rules.allowlists]]` syntax is used here. The workflow mounts this file read-only into its scanner container and passes `--config` explicitly; without that mount the default-only scan continued to flag the old sentence. The pinned tracked-history scan was rerun locally and passed; all other default rules remain active.
