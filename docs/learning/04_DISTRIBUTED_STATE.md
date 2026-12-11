# Caches, queues, retries and live state

Read `cache.py`, `work.dashboard`, `intel.process_review`, `close_job`, `reconcile_reviews`, `collab_socket.py` and [transactions/live-state notes](TRANSACTIONS_AND_LIVE_STATE.md).

Redis caches dashboard results to save repeat aggregation, not to own project data. The cache key includes tenant/user/filter and committed activity revision. A new committed activity changes the key; old entries expire after 60 seconds. SQL remains authoritative during Redis failure. A user-scoped key alone is insufficient if the same user belongs to multiple workspaces. Cache invalidation must follow every relevant domain mutation; test a warm cache before and after a write.

RabbitMQ carries job messages; Celery processes them. A queue decouples HTTP latency from review work, but enqueue acknowledgement is not completion. A message may be delivered again. Conditional claim prevents two workers doing the same queued attempt; version-fenced completion rejects stale results after cancellation/retry. This achieves guarded state transitions rather than magical exactly-once execution. External non-idempotent effects would require a provider-side idempotency design too.

Timeline: attempt v1 starts; user cancels, creating v2; user retries, creating v3; old provider response returns. The old completion predicate cannot match the active version and must not overwrite the new attempt. The scheduler looks for stale durable records, requeues with a bounded recovery count and eventually requires explicit retry. Retry budgets prevent a permanently bad record consuming resources forever.

WebSockets reduce user polling work but do not store messages themselves. The API persists messages and activity; SQL leases describe temporary presence. Lease expiry handles crash paths that never execute disconnect cleanup. Reconnection must fetch current data and authorize again. SQL polling snapshots are a practical current implementation; pub/sub could reduce high-fanout database work later, at the cost of another failure mode.

To debug, ask: which component owns truth, what was committed, was a task dispatched, which version did the worker claim, and is the lease expired? Inspect safe status IDs and metrics, not source/provider bodies. `verify_cache.py`, `check_redis_outage.sh`, `verify_worker.py` and `verify_reconciliation.py` test different layers. The outage script changes a running local service; run only on your own development stack and allow its trap to restore Redis.

Alternatives: inline review is simpler but ties request lifetime to provider latency; a PostgreSQL outbox would strengthen SQL-to-broker delivery; Redis pub/sub is useful for ephemeral fanout but not durable job ownership. Do not adopt all alternatives before measuring the current bottleneck.

Interview: What if the worker crashes after claim? Answer: the durable running record eventually becomes stale; bounded reconciliation dispatches a fenced new attempt. Follow-up: can the old worker still return? Yes; finalization must check version. Exercise: draw the cancellation timeline and point to the rejecting SQL predicate.

A reconnect bug can hide in a successful connection: if the browser remembers the old revision, it may skip fetching messages missed during downtime. `useChannelLive` resets that revision on disconnect. Tests deliberately reconnect at the same revision and require another authoritative fetch. Policy close1008 stops automatic retry because reconnecting cannot restore revoked permission. Network failures use bounded backoff instead. Leases handle crash cleanup; ordinary disconnect cleanup alone cannot establish truthful presence.
