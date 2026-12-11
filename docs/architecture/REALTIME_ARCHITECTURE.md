# Real-time architecture

Messages are written through REST and persisted in SQL. `collab_socket.live` authorizes the first bearer frame; `snapshot` rechecks the session, membership and channel on each snapshot. Blocking SQL work is moved out of the event loop. The socket announces revisions/presence; `useChannelLive.ts` refreshes authoritative query state and reconnects with bounded backoff.

Presence is a SQL lease rather than an immortal in-memory online flag. A lease expires after 45 seconds; typing lasts four seconds. Heartbeats renew active leases. The server limits frame size/types/rate, and disconnect cleanup releases the lease when possible. Abrupt process/network failure can skip cleanup, so expiry is essential.

A reconnect is a new authorization boundary. Never trust a previous connection's role or a workspace ID received from the client. Activity/history and notification read state persist across reloads; presence is deliberately ephemeral. Polling snapshots every two seconds is a simple current trade-off, not a high-fanout pub/sub implementation. Scaling to many sockets requires measuring database pressure and potentially using a broker/pub-sub revision fanout while retaining authorization checks.

Tests cover malformed auth/control frames, revoked sessions, tenant/channel mismatch, live membership removal, revisions and two-browser exchange/read persistence. Deterministic lease-clock acceptance proves expiry/cleanup and viewer typing denial. Hook tests prove 1/2/4/8/16/30-second backoff, reauthentication, same-revision catch-up, heartbeat cleanup, policy-close terminal state and malformed server-frame recovery. Browser interruption/revocation acceptance is recorded in TEST_RESULTS.md; this is a controlled transport interruption, not a representative packet-loss/load benchmark.

The browser authenticates with `{token}` as its first frame, never a URL query. Server state is `{type:"state", revision, online, typing}`. Client controls are only `{type:"heartbeat"}` or `{type:"typing"}`. Policy failures close1008; inactivity closes1001. A fresh connection resets the remembered revision, forcing SQL refetch even if the revision is unchanged. The client bounds/parses state before showing presence; invalid frames close1002 and enter bounded retry.

```mermaid
sequenceDiagram
  participant Browser
  participant Socket
  participant SQL
  Browser->>Socket: Connect, then bearer first frame
  Socket->>SQL: Validate session, membership, channel; renew lease
  SQL-->>Socket: Current revision and live leases
  Socket-->>Browser: state(revision, online, typing)
  Browser->>SQL: REST refetch durable message history
  Note over Browser,Socket: Transport interrupted; clear local presence
  Note over Browser: Bounded exponential backoff
  Browser->>Socket: New connection and bearer frame
  Socket->>SQL: Authorize again, read current revision
  Socket-->>Browser: New snapshot
  Browser->>SQL: Refetch even if revision unchanged
```
