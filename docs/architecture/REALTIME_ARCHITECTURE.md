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

Private channels are immutable at creation. Only explicitly granted current workspace members may read them; workspace administrators have no implicit private read permission. The creator and already-granted owner/admin can manage access. The creator cannot be removed through channel controls. Composite membership foreign keys cascade grants away on workspace removal; later rejoin requires a new grant. If no authorized manager remains, administrative recovery/ownership transfer is not yet implemented.

`channel_access.py` supplies shared channel/event predicates for REST, sockets, global message search, activity and notification/unread feeds. Mention delivery excludes nonmembers of a private channel, and previously persisted notices are filtered again at read time. Message writes and grant/revoke commands take the same PostgreSQL channel row lock; a blocked writer rechecks its grant after the lock is obtained. Current sockets revalidate access and close1008 after revocation. The thread hides its cached messages on that policy-close state. Public channels retain inherited workspace access.

Migration120 preserves existing channels as public. Downgrade refuses to remove privacy metadata if private channels exist: an old application would otherwise treat private content as public. Do not bypass this guard; restore/redeploy a privacy-aware version and plan an authorized data migration.

Read state uses durable `(channel_id,user_id)` watermarks, not notification flags. Acknowledgement requires a currently accessible channel and an existing message in that channel; viewers may acknowledge their own reads. SQL upsert only advances the watermark, so concurrent/delayed device requests cannot regress it. Unread counts include surviving messages from other authors above that watermark; edits do not create new unread messages and deletions reduce the count. Existing history starts unread; own messages are excluded. The explicit UI button acknowledges the latest loaded message; merely opening a channel does not claim the user read it. Other devices refresh channel counts within30 seconds. Workspace removal cascades cursors away. Revoking only a private grant retains its unread watermark for an explicitly authorized later regrant, but exposes no channel metadata while access is absent.

Channel mutations hold shared workspace/membership permission locks until commit and revalidate current rows after waiting. A missing locked SELECT must be rejected explicitly: SQLAlchemy populate_existing refreshes rows that exist, but does not evict an earlier identity-map object when a SELECT returns no row. The PostgreSQL smoke also verifies workspace removal during a genuinely blocked message write.
