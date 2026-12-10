# Real-time architecture

Messages are written through REST and persisted in SQL. `collab_socket.live` authorizes the first bearer frame; `snapshot` rechecks the session, membership and channel on each snapshot. Blocking SQL work is moved out of the event loop. The socket announces revisions/presence; `useChannelLive.ts` refreshes authoritative query state and reconnects with bounded backoff.

Presence is a SQL lease rather than an immortal in-memory online flag. A lease expires after 45 seconds; typing lasts four seconds. Heartbeats renew active leases. The server limits frame size/types/rate, and disconnect cleanup releases the lease when possible. Abrupt process/network failure can skip cleanup, so expiry is essential.

A reconnect is a new authorization boundary. Never trust a previous connection's role or a workspace ID received from the client. Activity/history and notification read state persist across reloads; presence is deliberately ephemeral. Polling snapshots every two seconds is a simple current trade-off, not a high-fanout pub/sub implementation. Scaling to many sockets requires measuring database pressure and potentially using a broker/pub-sub revision fanout while retaining authorization checks.

Tests cover malformed auth, revoked session, tenant/channel mismatch, live membership removal, revisions and two-browser exchange/read persistence. Forced packet-loss recovery and full lease-expiry acceptance remain gaps.
