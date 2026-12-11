# Documents, context and conversations

Start with frontend/src/KnowledgeAssistant.tsx. Knowledge retrieves workspace documents with TanStack Query. The editor submits a title, Markdown body and tags. PUT includes the version shown when editing. backend/app/intel.py edit_doc calls guarded_update, which matches both workspace and version in SQL. A competing edit returns 409, preserving the database winner. The form keeps the user's text so it can be recovered.

Source-grounded answers begin in intel.ask. retrieve in app/retrieval.py filters documents and source chunks by workspace before scoring candidates. It extracts unique query terms, bounds candidate queries, ranks occurrences and title matches, removes duplicate text and returns bounded excerpts. This is keyword retrieval. It does not compute semantic embeddings. The Demo provider quotes those excerpts with numbered references. No matching material produces an uncertainty response. Tests verify that an archived document disappears from retrieval.

The browser renders answers through SafeMarkdown. Raw HTML is skipped, unsafe protocols use the renderer's URL filtering, and images are excluded to prevent automatic requests to external tracking URLs. Source details are text previews with stored paths, line ranges and commits when available. Model prose remains untrusted. Safe Markdown rendering does not prove factual correctness or make source instructions trustworthy.

Conversation storage uses Conversation with workspace and user identity. thread_for verifies both. A colleague sharing the workspace can read shared knowledge but cannot open or delete another user's private conversation. tests/test_knowledge.py verifies this boundary. Provider calls receive only bounded recent history and selected excerpts, after external consent checks. No real paid calls were needed for these tests.

Interview answers:
- Why store sources with an answer? They make the context used at generation time inspectable even if a document changes later.
- Why does the browser need a version? It cannot safely overwrite a record based only on an old form snapshot.
- Does keyword search implement semantic RAG? It can provide retrieval context, but it cannot claim embedding similarity.
- How is Markdown different from trusted HTML? It is untrusted input transformed through a restricted renderer, with executable content excluded.

Exercises:
1. Add a test for a knowledge document in a second workspace and prove its distinctive phrase never appears in retrieval.
2. Open the same document twice, save one version and preserve the losing edit when the second save conflicts.
3. Inspect network requests while previewing an image and confirm no image request is made.
4. Add a bounded per-document version history without weakening concurrency checks.

Current limitations include no vector retrieval, no provider streaming, no knowledge version-history UI, and no automatic exactly-once guarantee for assistant submission after an ambiguous network failure. The UI tells users to inspect history before retrying.

Repository ingestion now starts in github_routes.index_repository. source_snapshot resolves a branch to an immutable commit and downloads Git blobs by validated SHA rather than following arbitrary URLs. eligible_path is shared with index_snapshot, so path exclusions apply both before a download and before storage. Blob count, bytes, UTF-8 decoding and time limits bound resource use. The transaction replaces chunks and updates the connection metadata together. A failed fetch preserves the previous index, and disconnect deletes only that workspace's connection chunks. Browser tests verify citations and deletion. The synchronous bounded path is suitable for small snapshots; asynchronous durable progress remains required for larger repositories.

app/embeddings.py now stores real PostgreSQL VECTOR(64) values and queries cosine distance. Provider, model and workspace filters prevent mixing incompatible vectors and crossing tenant boundaries. SourceChunk foreign keys cascade deletion into vectors. The deterministic hash provider tests the pipeline and numeric behavior; it cannot claim learned semantic relevance. The external adapter requires explicit consent and configured credentials. scripts/verify_vectors.py exercises the actual pgvector operator, model mismatch and vector-grounded context using test vectors.

For cosine distance, normalized vectors with identical nonzero components have distance zero. Search converts distance to similarity as 1-distance and applies a threshold. A zero or unrelated vector may yield no usable result; the assistant must tolerate missing context. The current exact scan is suitable for small bounded snapshots. Larger deployments need measured index selection and reindexing when models or dimensions change.


Knowledge revision checkpoint: `KnowledgeRevision` and migration100 retain immutable snapshots. `record_revision` is staged after `guarded_update(..., commit=False)`, so stale writes cannot publish a phantom revision. The caller commits both together. Project links validate the active tenant/project; historical project IDs remain snapshot facts. History is scoped and paginated separately; retrieval reads only current nonarchived documents. Existing legacy data gets one snapshot of its current version, never invented earlier versions. The editor prevents switching documents during save and invalidates revision caches on success.
