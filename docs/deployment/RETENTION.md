# Scheduled retention

Celery beat dispatches `devcollab.cleanup_expired_records` every five minutes. Each run processes at most 200 records per category and commits the batch as one transaction. Failed or interrupted sweeps roll back and a later beat run resumes. PostgreSQL workers skip locked candidates. The scope is service-wide, not a workspace administrator action.

| Data | Eligibility | Preserved |
|---|---|---|
| Account challenges and workspace invitations | Expiration timestamp at or before the sweep | Unexpired records |
| Tool preview | Expired and never confirmed | Confirmed issue references and unexpired drafts |
| Login session and refresh tokens | Session expired at least seven days ago | All refresh histories while their session could still authenticate, including used-token replay markers |
| Rate buckets | Earlier than the previous five-minute bucket | The active and preceding bucket |
| Assistant request content | Optional age threshold, terminal request and still contains its question | Queued/running requests, submission key, fingerprint, status, attempt fence and conversation history |

Set `ASSISTANT_REQUEST_RETENTION_DAYS` to a positive number to enable assistant request redaction. The default is `0`, so deployments keep existing request content unless the operator enables that policy. After redaction the original key still cannot create a new request. This option does not delete conversation messages and is distinct from the explicit conversation deletion action.

The repository job scheduler continues to reconcile expired worker leases independently. Repository disconnect/replacement removes stale source chunks and vectors in its existing transaction. This task does not expire notifications, audit history, reviews, source snapshots belonging to a connected repository, or workspace content. Confirm operational retention policy and backup requirements before enabling any additional content deletion.
