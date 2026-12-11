# Request lifecycle

Trace issue creation from `Projects.tsx` through `api.ts` to `work.create_issue` and `persist_issue`.

1. The form validates user input and disables duplicate submission. `api.ts` sends JSON and an in-memory bearer token; cookie refresh can restore authentication.
2. Nginx bounds the request, resolves the backend through Docker DNS and proxies the original API path. API body middleware independently counts bytes so direct access has the same ceiling.
3. FastAPI/Pydantic rejects invalid fields. Safe validation errors omit submitted input. `current_user` validates token claims and the database session.
4. `project_access(..., write=True)` verifies membership/role, project ancestry and archive status, and locks the project in PostgreSQL.
5. `persist_issue` validates related tenant resources, increments the project number, stages the issue and activity. It does not commit independently; its caller owns transaction completion.
6. Commit makes issue and audit durable together. Serialization returns the response. Metrics/logging use the route template and a fresh request ID, never raw query strings.
7. Query invalidation refreshes affected views. For optimistic board changes, a failed request restores the previous cache snapshot and then refetches authoritative state.

A 401 means authentication failed; 403 means a known actor lacks permission; 404 hides unavailable/scoped resources; 409 means conflict/read-only state; 422 means invalid input; 429 means throttled; 503 is a temporary dependency/configuration failure. Clients must not turn a 409 into an unconditional overwrite. Reload and let the user review conflicting changes.

Database session context managers roll back uncommitted work on close after errors. Committing inside a reusable helper would break atomic tool confirmation; this is why the shared helper stages work instead.
