# Database design

Read `backend/app/auth.py`, `work_models.py`, `intel_models.py`, `collab_models.py`, `github_routes.py`, `embeddings.py` and `tools.py` alongside migrations 010–130. SQLite is useful for isolated API tests; PostgreSQL is required to verify row locks and vectors.

```mermaid
erDiagram
  User ||--o{ LoginSession : owns
  LoginSession ||--o{ RefreshToken : rotates
  User ||--o{ Membership : joins
  Workspace ||--o{ Membership : scopes
  Workspace ||--o{ Project : contains
  Project ||--o{ Issue : plans
  Project ||--o{ Sprint : schedules
  Issue ||--o{ Comment : discusses
  Workspace ||--o{ Review : records
  Workspace ||--o{ Knowledge : documents
  Workspace ||--o{ Conversation : contains
  Conversation ||--o{ Turn : stores
  Workspace ||--o{ Channel : contains
  Channel ||--o{ Message : persists
  SourceChunk ||--o{ ChunkVector : embeds
```

This diagram is conceptual; exact SQL names/types/constraints are defined in the source. Review model metadata rather than copying diagram names into SQL.

Project `next_number` is incremented transactionally to allocate unique human identifiers. Issue `version` provides compare-and-swap conflict detection. Project row locks serialize structural graph/sprint/issue edits in PostgreSQL. Activity is staged with the business mutation and committed together. Tool preview claim, issue and audit share a transaction. Version fencing prevents late workers completing a replaced attempt.

Vectors use 64 dimensions, provider/model identity, a unique chunk/provider/model key and tenant filters on both chunk and vector. Exact distance scan is suitable for the bounded current dataset; no approximate-nearest-neighbor performance claim is made. Source disconnect/replacement deletes dependent chunks/vectors. Archive preserves work/history while making project writes read-only.

Foreign keys, unique constraints and indexes are necessary even when inputs are validated. A Python existence check alone cannot prevent two concurrent inserts. Tests in `scripts/verify_transactions.py` verify actual PostgreSQL allocation/conflicts/rollback/isolation; SQLite results cannot substitute for them. Plan schema upgrades and data backfills before deploying migrations to a database with real user data.

Knowledge revisions use a composite (document_id, version) primary key and publish in the same transaction as the current-document update. The migration backfills only the current stored version for legacy documents. History retains editor name/time/content/tags/archive/project association and is read-only through the API. The current table alone participates in RAG; archive preserves revision history. Retention/erasure policy must account for historical content before production use.

Private grants use `(channel_id,user_id)` as their primary key and a composite foreign key to `(workspace_id,user_id)` memberships with cascade deletion. A grant cannot outlive workspace membership. Scoped events carry a channel foreign key; activity/inbox queries apply current channel access before pagination and unread aggregation. Channel parent-row locks order grants, revocation and message writes; verify_private_channels.py waits for an actual PostgreSQL blocked writer to verify the ordering.

Migration130 adds channel read cursors with a nonnegative check, composite member FK cascade and channel/user primary key. The message watermark is deliberately not a message FK: deleting a message must not roll the watermark back. The API verifies supplied nonzero IDs belong to the authorized channel before advancing. Counts use the existing `(channel_id,id)` message index and exclude the reader's messages. No large-channel capacity benchmark has been executed.
