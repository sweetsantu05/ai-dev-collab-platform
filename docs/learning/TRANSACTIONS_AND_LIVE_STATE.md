# Transactions and live state
Read backend/app/work.py, especially project_access, create_issue and edit_issue. project_access locks the PostgreSQL project row before structural writes. Two creators serialize before incrementing next_number, so they cannot receive the same issue identifier. The lock lasts until commit or rollback.

An issue's version is a compare-and-swap precondition. Two clients may read version 1. The first update advances it to 2. The second update affects zero rows and returns 409. Its transaction cannot append an activity record. scripts/verify_transactions.py checks this with concurrent HTTP requests and separate database sessions.

Try changing two browser sessions simultaneously. Reload the losing session before applying its intended edit. Interview question: why is an application-side version comparison followed by an unconditional UPDATE unsafe? Another transaction could write between those operations. The version belongs in the SQL WHERE clause.

Live WebSocket state in backend/app/collab_socket.py is a revision signal. Durable messages remain in SQL, and the browser refetches them when the workspace revision changes. This supports reconnection without claiming pub/sub is durable. Presence uses a 45-second SQL lease, renewed by heartbeats, with four-second typing expiry. Abrupt disconnects can remain visible until lease expiry. Polling every two seconds has a cost proportional to connected sockets; measure before replacing it with Redis fan-out.

The first socket frame carries a short-lived bearer token. Each snapshot validates both session and membership. Tenant identity from the URL is never sufficient. Malformed non-object frames must close with policy code 1008, which tests/test_collaboration.py checks. Tokens belong in neither URLs nor access logs.

Exercise: add a test that removes membership during an open connection and confirms the next heartbeat closes it. Then inspect whether all SQL leases expire or are released.

AccountSecurity.tsx uses the session API's current flag rather than decoding unverified browser token claims. auth.sessions verifies the bearer through authenticated before selecting logins belonging to the user. revoke scopes its UPDATE by both user ID and session ID, so a guessed identifier cannot revoke someone else's session. replace_password hashes the replacement and revokes every login in one transaction. The browser reloads the login document after success to discard in-memory tokens and query data.

Interview exercise: explain why hiding the revoke button is insufficient. Test the direct DELETE endpoint with another account's session ID, then confirm that account still authenticates. tests/test_identity.py contains this regression. tests/test_roles.py demonstrates why owner is assigned only by the ownership-transfer endpoint, not the general role input.

Projects.tsx reorders cards using persisted numeric positions. Moving before a neighbor uses a gap or midpoint rather than a browser array index. A mutation first snapshots the query, paints the new position, restores the snapshot on failure and refetches durable state. The Chromium workspace test injects an HTTP 503 and asserts rollback. Repeated midpoint insertion eventually needs position rebalancing; the current implementation has finite precision and this remains an explicit scaling gap. Test cross-client conflicts before introducing automatic rebalance.

A job attempt also needs concurrency control. intel.close_job now uses the version loaded when an attempt claimed running state. Cancellation advances that version, and explicit retry advances it again. A late worker therefore cannot overwrite the newer attempt even if its status is running again. tests/test_intel.py reproduces this sequence with independent sessions. This is a fencing token pattern: status alone cannot identify the authorized attempt.

Retries remain at-least-once delivery operations. The versioned retry transition admits one request. Duplicate queued deliveries still race on process_review's queued-to-running UPDATE. The PostgreSQL job record is durable; automatic recovery of lost broker messages is still an outstanding requirement.
