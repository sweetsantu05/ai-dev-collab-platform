# Identity, RBAC and tenant isolation

Start with `auth.authenticated`, `current_user`, `require_member`, `require_manager`, `refresh` and the permission matrix. Authentication establishes the actor; authorization decides whether that actor may operate on a particular resource now.

The access JWT is a signed claim, not encrypted secret storage. This application checks issuer, audience, expiry and a live SQL session. Revocation matters before JWT expiry, so deleting a browser token alone is insufficient. Refresh tokens are opaque random values stored as hashes; rotation plus a conditional one-use claim detects replay. Argon2 hashes passwords with a memory-hard algorithm; plain SHA256 is unsuitable for passwords even though digesting a high-entropy random refresh token is appropriate.

A workspace role is not global. A user can manage workspace A and only view B. Parent ancestry must also match: checking membership in A and then loading a project by ID alone could expose B. `project_access` binds both. Private conversations additionally bind the current user. WebSockets revalidate session/membership continuously; tool confirmation rechecks write permission after preview creation.

Dry run: user previews an issue while a developer. An owner changes the user to viewer. Confirmation must fail even though the preview is unexpired and user-owned. This separates an earlier intention from authority at the moment of a write.

Origin checks defend cookie refresh/logout against cross-site requests. SameSite and HttpOnly help but do not solve all browser threats. XSS can still act through the victim's application; safe Markdown and CSP reduce that attack surface. `http_security` omits submitted values from validation errors and bounds bodies before JSON parsing. Rate buckets are durable SQL state; Redis outage cannot disable authentication limits.

Common mistakes: trust a disabled button as enforcement; put JWTs in URLs; log raw requests; use a client-provided role; authorize a parent but forget nested ancestry; allow a provider to select arbitrary tools/URLs. Debug negative scenarios with two synthetic users and two workspaces. Compare response status and resulting database state without dumping bearer tokens.

Security trades latency for live checks and SQL rate writes. PostgreSQL RLS could add defense in depth but is not implemented here; it needs safe session-context management and its own tests. External OAuth/mail/provider integration and operational secret rotation remain separate requirements.

Interview: Does a valid JWT prove permission? Concise answer: no, it proves verified claims; current session and resource authorization must still pass. Follow-up: show membership removal closing a socket. Practice: write a test where a valid user substitutes a foreign project ID under an authorized workspace; expect denial and unchanged data.

Private access must be checked at every read surface, including search results, old notifications, unread counts and live sockets. Protecting only the message endpoint still leaks data through those secondary paths. `channel_access.py` shares the SQL predicate, while workspace membership is checked separately. The membership foreign key revokes grants on removal; deleting a UI button cannot provide this guarantee. A lock acquired before checking a private grant prevents a writer that waited behind revocation from using its earlier authorization. The PostgreSQL smoke proves that exact blocked-write boundary.

An ORM identity map is not a live permission service. During a blocked write, another transaction can delete membership after the first permission check. A new SELECT returning no rows does not automatically erase the session's old object. The mutation helper explicitly requires the fresh locked row to exist, then refreshes role/archive state before checking authority. `verify_private_channels.py` waits for a real blocked database writer and removes its membership; this catches a race that sequential SQLite tests cannot prove.
