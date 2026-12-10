# HTTP, FastAPI, SQLAlchemy and PostgreSQL

Read the [request lifecycle](../architecture/REQUEST_LIFECYCLE.md) next to `main.py`, `work.create_issue`, `persist_issue` and `work_models.py`. An HTTP request contains a method, path, headers and optional bytes. JSON is a serialization format, not an authenticated object. FastAPI parses/validates it, resolves dependencies and serializes the returned model.

A sync `def` endpoint runs blocking work through the framework's worker thread facilities. An `async def` endpoint must yield control during I/O; calling a blocking SQL/provider function directly on its event loop prevents other connections from progressing. `collab_socket.py` uses thread offloading for SQL snapshots. Threads share process memory; separate API/Celery processes do not share ordinary Python dictionaries. More async syntax alone does not make queries faster.

SQLAlchemy maps objects to SQL and tracks a unit of work. PostgreSQL stores committed rows, constraints and indexes. A session is not the database itself. `flush()` sends pending SQL and can detect a constraint conflict; `commit()` makes the transaction durable. Rollback removes all changes in the current transaction, including audit rows. A helper that commits too soon can leave an orphan preview/audit when a later step fails.

Dry run: two requests read issue version 4. The first conditional update matches `(id, version=4)`, writes version 5 and commits. The second matches no row and returns 409. Without the predicate, the second silently overwrites the first. `project_access(..., write=True)` also locks the parent project so numbering, graph edits and moves serialize. SQLite does not reproduce PostgreSQL row-lock behavior, so `scripts/verify_transactions.py` uses the actual service.

```sql
-- Run only against your own synthetic development data.
SELECT project_id, status, count(*)
FROM issues
WHERE archived = false
GROUP BY project_id, status;
```

Confirm table/column names in ORM metadata before executing SQL. Bind values rather than formatting user input into SQL. Indexes speed suitable lookups but cost space and write work; a low-selectivity status-only index may be less useful than a project+status predicate. The N+1 problem is issuing one child query per parent; count actual statements before changing eager loading. Use EXPLAIN on synthetic data and compare query plans at realistic cardinality.

Alembic migrations describe ordered schema changes. `upgrade head` applies them; it is not a backup. Vector extension setup requires PostgreSQL privileges and migration 070. Do not edit an already deployed migration to add new production behavior; create a new revision and rehearse upgrade/restore on a disposable clone. Review cascading deletes because deleting a repository intentionally removes derived chunks/vectors.

Common mistakes: commit in every helper; swallow IntegrityError without rollback; trust an ID without tenant predicates; assume a unit test proves production locking; add an index without measuring. Debug via safe request IDs, status, SQL plans and small synthetic reproductions. Production logs hide SQL parameters to avoid source/credential leakage.

Interview: How do optimistic versions differ from row locks? Answer: versions reject stale client intent; locks serialize conflicting transaction sections. They solve related but different races. Follow-up: why does a locked current issue still need the client version? Exercise: run the concurrency smoke, then explain why one audit event is expected rather than two.
