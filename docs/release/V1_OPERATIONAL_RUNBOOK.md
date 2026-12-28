# V1 operational rehearsal and release gate

This runbook describes the proposed service order and test evidence. No production environment, DNS, TLS endpoint, external mail service, alert destination or off-host backup has been configured by this branch. Use [production preparation](../deployment/PRODUCTION_DEPLOYMENT.md) and [backup/recovery](../deployment/BACKUP_AND_RECOVERY.md) before operating a real deployment.

## Before a staging rollout

1. Confirm the exact commit proposed in PR #6 and both hosted workflows. Resolve the stacked PR bases from #2 through #6 only after explicit merge approval. Record image digests and a reviewed dependency/image scan for those exact artifacts.
2. Provision private PostgreSQL with pgvector, Redis and RabbitMQ, persistent database/broker storage, a trusted HTTPS proxy with WebSocket upgrade, and a separate secret source. Keep internal services off public interfaces. Set `APP_ENV=production`, PostgreSQL `DATABASE_URL`, a stable random `JWT_SECRET`, exact HTTPS `FRONTEND_ORIGIN`, and SMTP host/from. Configure SMTP login as a pair when the approved provider requires it. Verify approved external egress routes and an isolated test inbox before any real send.
3. Define an RPO/RTO and take an encrypted off-host backup. Restore it to an independent staging target and check migration revision, pgvector, tenant samples and source citations. A same-service local restore is only a mechanics check.
4. Exercise approved staging identities, repository access and model calls only with explicit consent and spending authorization. Do not use synthetic pass counts as live-provider quality evidence.

## Rollout and checks

Stop writers or use a rehearsed compatible deployment window. Run one Alembic migration job, then replace API, worker, scheduler and edge processes. The readiness endpoint must match the applied migration head. Check authenticated create/read/update, foreign-tenant denial, browser refresh, repository/review worker dispatch and WebSocket reconnect. Inspect aggregate queued/running/failed outbox and job counts without exposing recipient, token, source or model content. Verify a staged verification/reset/invitation flow in the authorized inbox, including expiry and single use. Confirm alert delivery to the chosen operator and measure latency/error rates under representative traffic.

If migration or readiness fails, stop new writes, preserve the old database and logs, and restore only into a separate target. Do not downgrade a live database blindly; later revisions can have irreversible data effects. Switch back to the prior application and compatible database together only after an isolated rollback rehearsal. SQL jobs and SMTP are at least once; decide whether a retry can repeat an external action before resuming workers. Record incident time, restore point, validation results and measured RPO/RTO without secrets.

## Current stop conditions

Keep PR #6 draft and make no production release claim while live SMTP/private GitHub/model acceptance, off-host restore, HTTPS and alert routing, manual assistive-technology QA, representative load and independent security review remain unverified. The [release report](V1_RELEASE_REPORT.md) records current local and CI evidence separately from these gates.
