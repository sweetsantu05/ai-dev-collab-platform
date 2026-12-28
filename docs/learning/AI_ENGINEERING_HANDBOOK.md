# DevCollab AI engineering handbook

This handbook describes the implemented Phase 2 system. Begin with the deterministic demo provider and synthetic workspaces. A live provider is a separate, consented staging gate; demo scores do not prove model intelligence. Read [architecture audit](../ai/AI_ARCHITECTURE_AUDIT.md), [request reliability](../ai/REQUEST_RELIABILITY.md), [security review](../ai/AI_SECURITY_REVIEW.md), and [evaluation](../ai/AI_EVALUATION.md) alongside the code.

## System map

```mermaid
flowchart LR
  UI[AI studio: context, consent, draft] --> API[FastAPI authorization]
  API --> ASSIST[Durable assistant request]
  API --> REVIEW[Durable review job]
  API --> AGENT[One-step agent]
  INDEX[Authorized repository snapshot] --> CHUNKS[(Source chunks)]
  KNOW[Versioned knowledge] --> CHUNKS
  CHUNKS --> KEY[Scoped keyword retrieval]
  CHUNKS --> VEC[(pgvector embeddings)]
  KEY --> RAG[Ranked authorized sources]
  VEC --> RAG
  RAG --> ASSIST
  ASSIST --> PROVIDER[Demo or consented OpenAI]
  PROVIDER --> CITE[Citation validation]
  CITE --> THREAD[(Private conversation)]
  AGENT --> TOOLS[Allowlisted tool schemas]
  TOOLS --> PREVIEW[(Private expiring preview)]
  PREVIEW --> CONFIRM[Explicit confirmation and recheck]
  CONFIRM --> ISSUE[(Issue)]
```

The assistant's upstream OpenAI response uses streaming frames; DevCollab emits newline-delimited JSON to the browser. These are distinct transports. The database keeps durable request identity and attempt state. Redis is not the source of request truth.

```mermaid
sequenceDiagram
  actor User
  participant Browser
  participant API
  participant SQL as PostgreSQL
  participant Retrieval
  participant Provider
  User->>Browser: Choose scope, question, consent
  Browser->>API: Submit with UUID key
  API->>SQL: Recheck access, cap active work, persist key/fingerprint
  API-->>Browser: Queued request ID
  Browser->>API: Claim stream attempt
  API->>SQL: queued → running with attempt fence
  API->>Retrieval: Search authorized scope
  Retrieval-->>API: At most five clipped sources
  API->>Provider: Bounded question, sources, recent same-scope turns
  loop Each delta
    Provider-->>API: Text delta
    API->>SQL: Persist partial only if attempt still running
    API-->>Browser: NDJSON delta
  end
  API->>API: Validate numeric citations against source IDs
  API->>SQL: Fence completion and save private conversation
  API-->>Browser: Done with conversation ID
```

## Concepts applied to the code

Each row gives the plain idea, its reason, the actual implementation, a concrete example, and a failure mode or trade-off. Paths are relative to the repository root.

| Concept | Idea and why it matters | DevCollab path and example | Trade-off or common mistake |
|---|---|---|---|
| LLM | A model predicts useful text from supplied context; it has no inherent permission to read or change this workspace. | `backend/app/ai_provider.py` implements `Demo` and configured `OpenAI`; the UI labels demo output. | Fluent text can still be wrong. Never treat it as an authorized database command. |
| Token | A provider's unit of input/output accounting, not a word. Bounds protect time and spending. | `openai_settings()` validates `OPENAI_MAX_OUTPUT_TOKENS` in 1–4096; the default is 2200. | The adapter does not return actual usage. Do not invent token counts or costs. |
| Context window | The provider can process only a bounded amount of supplied text. | `backend/app/assistant.py` sends at most three clipped same-scope history turns and up to five 1,500-character source excerpts. | More text can crowd out relevant evidence and may expose unnecessary material. |
| Prompt engineering | The system instruction frames the task and treats source content as data. | `OpenAI.answer()` requests numbered citations and uncertainty; `OpenAI.review()` requests schema-shaped findings. | Prompt wording alone is no security boundary; schemas and access checks must enforce it. |
| Embedding | A numeric representation used to compare text beyond exact words. | `backend/app/embeddings.py` supplies a 64-dimensional hash demo for infrastructure tests or configured OpenAI embeddings. | The hash demo is not semantic quality evidence. Space/provider/model compatibility must match. |
| Vector database | Storage and search over embedding vectors. | `ChunkVector` in `backend/app/embeddings.py` persists workspace, provider, model and pgvector values. | Mixing embedding spaces produces meaningless distances; the query filters identity. |
| Cosine similarity | Compares vector direction; larger normalized similarity suggests closer meaning. | `vector_search()` orders by pgvector cosine distance and returns similarity with source metadata. | A high score is not proof of factual relevance or authorization. |
| pgvector | PostgreSQL extension for vector columns and distance operators. | `ChunkVector.embedding` uses `Vector(64)`; `scripts/verify_vectors.py` checks real PostgreSQL scope cases. | SQLite unit tests cannot prove pgvector behavior; run the integration script. |
| Chunking | Dividing a source into retrievable pieces while preserving location. | `backend/app/retrieval.py::chunk_lines()` separates Markdown headings/code declarations, bounded to 35 lines and 6,000 characters; source line ranges survive. | Too-small chunks lose context; too-large chunks dilute ranking and context budget. |
| Semantic search | Searching embeddings for related concepts without matching exact terms. | `vector_search()` embeds a query after provider/consent checks and retrieves scoped source chunks. | No vectors or unrelated project links must return empty, never a wider fallback. |
| Hybrid search | Combining lexical and vector ranks. | `hybrid_search()` fuses up to ten keyword and five vector candidates by reciprocal rank and returns five IDs. | Scores from different methods cannot be compared directly; rank fusion is intentionally simple. |
| RAG | Retrieve authorized material before generation so the answer can reference it. | `assistant.generate()` calls keyword/vector/hybrid retrieval and sends only its bounded sources to the provider. | Retrieval quality and answer quality are separate; a missing source should produce a limitation. |
| Grounded generation | Tie workspace claims to the supplied evidence. | The provider sees numbered sources; `backend/app/citations.py` maps answer numbers back to actual IDs. | Numeric validity does not prove the sentence is supported; manual quality review remains. |
| Hallucination | A plausible claim that the supplied evidence does not support. | Demo's no-source answer states missing support; unsupported numeric citations fail completion. | A valid `[1]` can still accompany an unsupported claim. Evaluate answer support separately. |
| Structured output | Parse model text into a bounded typed shape. | Pydantic `ReviewOutput` and `ToolProposal` in `backend/app/ai_provider.py`; `backend/app/agents.py` validates against discriminated tool-call schemas. | JSON syntax alone is insufficient; reject unknown fields, names and foreign IDs. |
| AI agent | A model-directed step toward a goal, with server-enforced limits. | `backend/app/agents.py` permits one proposal and one authorized tool call per request. | Multi-step autonomy increases attack surface; this design has no recursive loop. |
| Tool calling | The model suggests an operation; the server decides if it is allowed. | `backend/app/tools.py` allows source search, project/issue lookup and private issue draft. | Never execute a model-supplied shell command or SQL string. |
| Human in the loop | A person reviews a proposed state change before it occurs. | `ToolPreview` expires in ten minutes; `/confirm` checks identity, project state and version before one issue insert. | A preview is not approval. Rechecking at confirmation prevents stale authority. |
| Prompt injection | Untrusted text attempts to become an instruction. | Planner input in `backend/app/agents.py` contains only the user's task and selected project, not retrieved text; `backend/tests/test_agents.py` uses a hostile document. | The secret scanner and prompt text are defense in depth, not universal protection. |
| Evaluation | A repeatable dataset and metrics reveal regressions without claiming universal intelligence. | `backend/evaluation/corpus.json`, `backend/tests/test_ai_evaluation.py` measure recall@5, precision@5, MRR@5, tool selection and latency. | Small synthetic keyword scores do not transfer to real LLM quality. |
| Provider abstraction | A common contract lets demo and configured external calls share product flows. | `Provider` protocol, `Demo`, `OpenAI` and `intel.checked_provider()`; mocked tests never make paid calls. | Abstract only shared behavior; provider-specific failures still need normalization. |
| Streaming | Deliver partial output while preserving a recoverable record. | `OpenAI.stream_answer()` reads upstream frames; `assistant.generate()` writes fenced partials and emits NDJSON to `frontend/src/KnowledgeAssistant.tsx`. | A failed stream may briefly show text that final citation validation rejects. |
| Async processing | A long job runs outside the request without losing durable state. | `backend/app/intel.py` review jobs and `backend/app/repository_jobs.py` indexing use Celery/RabbitMQ with SQL status/recovery. | Broker delivery is not the durable result; version fencing prevents stale workers winning. |
| Idempotency | The same request key returns the same work instead of duplicating it. | `AssistantRequest` stores `(workspace,user,submission_key)` plus fingerprint; `ToolPreview` confirmation uses a versioned claim. | A reused key with changed input must conflict; a deleted request keeps a tombstone. |
| AI observability | Bounded metrics reveal latency/state without leaking content. | `backend/app/observability.py` exports fixed-label histograms, agent/preview counters and SQL assistant-state gauges. | Never label metrics with prompts, source IDs, user IDs or model-provided strings. |

## Practical walkthroughs

The v1 PR analysis path in `backend/app/pr_intelligence.py` demonstrates a narrow AI boundary: `github_routes.pull()` first authorizes the workspace and connected repository, the endpoint clips changed-file patches, and `checked_provider()` requires fresh consent for an external model and screens likely secrets. `verified_citations()` checks that numeric references name supplied sources; `OpenAI.review()` keeps only findings with exact changed-line evidence. A cited draft can still be wrong, so the UI asks a human to inspect the complete PR. Compare this with `mail_outbox.py`, where SQL records the durable obligation and a TLS Celery worker may deliver at least once. The notification socket carries no AI or mail content, only a revision that triggers a new authorized REST read.

1. **Trace a project question:** In `frontend/src/KnowledgeAssistant.tsx`, select Project and choose one. `assistant.submit()` validates context and persists the scope in the fingerprint. `assistant.generate()` retrieves only matching documents, linked repositories, issues and sprints, then rechecks access during each delta. Inspect source cards and numeric citations before using the answer.
2. **Trace an issue suggestion:** In the review card, choose **Prepare issue draft**. `frontend/src/IntelPanel.tsx` passes visible finding evidence to `ToolsPanel.tsx`; the user chooses a project. `tools.invoke()` writes only a private preview. `/confirm` checks current permissions and issues one atomic create. Discarding the preview does not write an issue.
3. **Trace a failure:** Submit a durable assistant request, interrupt the browser stream, then reload. `frontend/src/KnowledgeAssistant.tsx` recovers the stored request status; retry requires a stopped attempt and fresh external consent. `backend/app/assistant.py` fences old producers by attempt number. Inspect the partial before an explicit retry.
4. **Evaluate locally:** Run `cd backend && uv run pytest -q -s tests/test_ai_evaluation.py`. The printed `AI_EVALUATION` record measures deterministic retrieval and tools with synthetic repository files and documents. Follow `docs/ai/AI_EVALUATION.md` before interpreting the numbers.

## Forty practical interview questions and answers

1. **What is an LLM allowed to do in DevCollab?** Produce proposed text or one allowlisted tool proposal. Authorization and writes remain server decisions.
2. **Why cap output tokens?** It bounds provider work and spending exposure; `openai_settings()` validates the configured maximum before network I/O.
3. **Why clip conversation history?** It limits context size and accidental disclosure; only the last three same-scope turns are sent.
4. **Can a prompt instruction replace access control?** No. `require_member`, `project_access` and source queries enforce scope in SQL.
5. **What does a demo embedding prove?** It proves vector storage and filtering paths, not semantic relevance from a real model.
6. **Why store provider and model with each vector?** Distances across incompatible embedding spaces are not meaningful.
7. **What is cosine distance used for here?** Ordering scoped repository chunks by query-vector proximity in pgvector.
8. **Why run a PostgreSQL vector integration script?** SQLite cannot exercise the pgvector column/operator and tenant-link query.
9. **How does chunking retain a citation location?** Each indexed chunk stores original first and last source line numbers.
10. **What happens when one source line exceeds the chunk budget?** The indexer skips that overlong line rather than publishing an unbounded chunk.
11. **Why not fall back to workspace search for an empty project?** That would leak unrelated project material through a broader result set.
12. **Why use reciprocal rank fusion for hybrid search?** It combines orderings without pretending keyword counts and vector distances share a scale.
13. **What is RAG's main trust boundary?** Retrieval may supply data, but source text cannot authorize operations or override system rules.
14. **Does a valid citation number prove groundedness?** No. It proves reference identity only; semantic support still needs evaluation.
15. **How does the app handle an out-of-range citation?** Completion fails before a durable conversation message is saved.
16. **What should an unanswerable question return?** A clear missing-evidence limitation, rather than a fabricated workspace claim.
17. **Why use Pydantic for review findings?** It bounds fields, severities and count before findings are published.
18. **Why require exact review evidence?** It drops findings that cannot point to any submitted source excerpt.
19. **Can a model invent a tool name?** It can propose text, but the discriminated allowlist rejects unknown names with 422.
20. **What is the agent's call budget?** One provider proposal, one validated tool, no recursive calls or automatic confirmation.
21. **What does `draft_issue` actually write?** A private expiring preview, not an issue; confirmation is a different endpoint.
22. **Why recheck a preview at confirmation?** Role, membership, project status and links may have changed since drafting.
23. **How is duplicate confirmation handled?** A versioned claim creates one issue; replay returns its existing ID.
24. **How can retrieved prompt injection affect the planner?** It cannot enter the current planner input; the planner sees only the user's bounded task and selected project.
25. **Why still scan for likely secrets?** It stops recognizable credentials before external transmission, though it is heuristic.
26. **What requires external provider consent?** Each operation or recovery/retry that would send selected content to a configured external provider.
27. **Why use a provider protocol?** Demo and configured OpenAI can share API/UI flows while tests use deterministic or mocked output.
28. **How are upstream provider errors exposed?** As generic bounded messages; raw response bodies and credential-bearing details are not returned.
29. **What does assistant streaming persist?** Request identity, attempt, status and fenced partial text in SQL, then a private completed conversation.
30. **What if two clients stream the same queued request?** One queued-to-running claim wins; the other receives a conflict.
31. **What if a cancelled producer emits another delta?** Its attempt/status update affects zero rows, so it stops without winning completion.
32. **How does the browser recover after refresh?** It reads the saved request status and explicitly resumes or retries eligible work.
33. **Why is Redis not the idempotency store?** Durable identity and replay must survive cache loss and worker restart, so SQL owns them.
34. **How are review worker races controlled?** Claimed row version and status fence late results; reconciliation recovers abandoned jobs within a budget.
35. **What does the active-request cap count?** Queued and running durable assistant requests per user, across workspaces; completed/cancelled work releases capacity.
36. **Can a duplicate key replay at capacity?** Yes, if its fingerprint matches; it does not create another active request.
37. **Which evaluation metrics are reported?** Recall@5, precision@5, MRR@5, tool-selection accuracy and local API p95 for the synthetic corpus.
38. **Why is local p95 not an SLA?** It measures a tiny TestClient fixture on one host, without real model or production load.
39. **What AI data appears in Prometheus labels?** Only fixed mode, scope, provider, outcome and status values; no prompts or tenant/user IDs.
40. **When may live provider quality be claimed?** After an approved synthetic staging run with credentials, explicit spending authorization, source-support review and recorded results.
