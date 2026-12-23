# Algorithms and data structures with dry runs

## Dependency graph

`work.add_dependency` builds adjacency collections and checks whether adding an edge creates a cycle. A naive approach repeatedly queries the database at every step. The implemented in-memory traversal works on the project's loaded edges and uses a visited set. Trace A→B and B→C: adding C→A reaches C from A and must fail. A self-edge fails immediately. Traversal is O(V+E) time and O(V+E) storage including the graph; the visited set avoids repeated work. Project locks serialize competing graph edits. Practice: explain why two separately valid concurrent edges can collectively create a cycle without serialization.

## Persistent lane order

Issues sort by `(position, id)`. Earlier implementations sent midpoint floats from the browser. `work.move_issue` now reads the stored lane under the project lock and places the moved issue before/after an authorized anchor. For positions 1024 and 2048, insertion yields 1536. Repeating insertions eventually leaves no representable gap; the lane is renumbered in 1024 increments and affected versions advance atomically. Loading a lane costs O(n) memory; finding/renumbering costs O(n), plus database ordering O(n log n) absent a suitable index plan. This is a practical small-project strategy, not infinite-precision fractional indexing. Test missing/moved/archived anchors and stale versions. Practice: dry-run insertion when two neighbors have identical positions.

## Keyword retrieval

`retrieval.tokens` normalizes query terms; `retrieve` ranks a bounded candidate set from documents/chunks. Dictionaries hold result records; sets support token overlap. A naive all-repository scan scales with total bytes. Current bounds control request work but can miss a relevant chunk outside the candidate window. Score sorting is O(c log c) for c candidates; token processing is proportional to candidate text. Read the actual score before describing it in an interview; this is not BM25 or a search engine. Practice: build three synthetic passages with ambiguous terms and measure rank changes without a model call.

## Vectors

`embeddings.embed` demo mode hashes words into 64 signed buckets and normalizes length. Hash collisions are expected, so these vectors test plumbing rather than semantic meaning. `vector_search` uses pgvector cosine distance after tenant/provider/model filters. For unit vectors (1,0) and (0,1), dot product is zero and cosine distance is one; equal vectors have distance zero. Exact scan is roughly O(n·d) plus top-k ordering, d=64 here. Zero/invalid vectors, wrong dimensions and incompatible models need explicit handling. Practice: compare exact retrieval results after changing the model identifier; incompatible vectors must disappear.

## Pagination and lookup

Lists preserve display order; dictionaries provide keyed grouping; sets prevent duplicate visitation. Limit/offset is bounded per response but large offsets still cause database work and inserts may shift boundaries. Keyset pagination compares a stable ordered key and is a future alternative. A hash lookup is average O(1), not a guarantee that all endpoint work is O(1). SQL round trips, serialization and network cost often dominate. Practice: inspect an EXPLAIN plan before proposing a new index.
