# AI and retrieval architecture

The default `Demo` provider detects a narrow Python bare-except pattern and quotes retrieved passages. It is deterministic and visibly labeled. It is not a general AI model. `OpenAI` is configurable and requires explicit consent at the calling boundary; no paid calls have been made for recorded acceptance.

`github_routes` obtains an approved fixture/public/configured repository snapshot at an immutable commit. `retrieval.index_snapshot` excludes unsafe/secret-like content, splits bounded line chunks and replaces the snapshot atomically. Keyword retrieval tokenizes the question and ranks a bounded candidate set. `embeddings.embed_repository` persists fixed-dimension vectors with provider/model identity; `vector_search` applies tenant/model filters and cosine distance. Deterministic hash vectors exercise infrastructure, not semantic quality.

```mermaid
flowchart LR
  Approved[Approved source snapshot] --> Filter[Path and secret filtering]
  Filter --> Chunks[Line-numbered chunks]
  Chunks --> SQL[(SQL source records)]
  Chunks --> Embed[Explicitly configured embeddings]
  Embed --> Vectors[(pgvector)]
  Question --> Retrieve[Scoped keyword or vector retrieval]
  SQL --> Retrieve
  Vectors --> Retrieve
  Retrieve --> Answer[Demo or consent-gated provider]
  Answer --> Thread[Private conversation and citations]
```

Source excerpts remain untrusted data. The prompt asks for cited, uncertain answers, but text generation does not prove correctness. The UI shows source text/path/commit/lines for human inspection. Review findings have schema validation and unsupported source locations lose their line claim. Embedding output is bounded before JSON parsing and checked for shape, indexes, dimensions and finite numeric values.

Current limits: synchronous bounded snapshots, exact vector search, no large incremental ingestion, no live semantic-quality evaluation, no autonomous model-selected tools. The separate controlled-tool registry has an explicit preview/confirm boundary; see CONTROLLED_TOOLS.md.

The current assistant uses the durable request/stream interface in assistant.py; see ASSISTANT_STREAMING.md for key claims, cancellation, interrupted partials, erasure and legacy compatibility.
