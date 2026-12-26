# Phase 2 AI architecture audit

## Checkpoint and evidence

`feature/advanced-ai-intelligence` starts from `2a36aa6990c663f6352d1df3197fbabeef0ff62b`, the verified head of the still-open draft Phase 1 PR #2. Its push and PR Actions runs (`51586664196`, `51586668987`) passed. `main` remains at `0bf099eea3d1d19109822e7adf9580ee2f7b140f`. Phase 1 has **not** been merged; the Phase 2 PR must target or explicitly depend on the Phase 1 branch. The user's completion report is an intent statement, not evidence that every Phase 1 milestone or release gate is closed. The frontend audit and continuation log still mark broad assistive-technology, all-state, and production performance acceptance open.

This audit reads the current source, the existing architecture/security notes, SPEC sections 20–24, the feature matrix, and focused tests. Existing hosted CI is a regression baseline for that exact parent SHA, not evidence for new Phase 2 behavior. Live OpenAI/GitHub credentials and paid calls were not used. Deterministic hash vectors test infrastructure, not semantic quality.

Audit checkpoint regression: the existing assistant, review, provider-validation, embedding and controlled-tool tests passed **33/33** locally with the locked backend environment. This is a focused baseline, not a live provider or PostgreSQL quality evaluation.

## Current data and execution path

```mermaid
flowchart LR
  A[Authorized repo snapshot or knowledge edit] --> B[Source and secret filters]
  B --> C[(Workspace-scoped SQL chunks and documents)]
  C --> D[Bounded keyword retrieval]
  C --> E[Explicit embedding job and pgvector]
  D --> F[Durable assistant request]
  E --> F
  F --> G[Consent-gated demo or OpenAI provider]
  G --> H[Version-fenced partials and private conversation]
  I[Validated tool call] --> J[Expiring private preview]
  J --> K[User confirmation and atomic authorized write]
```

| Area | Actual implementation and verification | Gap or limit |
|---|---|---|
| Provider | `backend/app/ai_provider.py`: deterministic `Demo`, configured `OpenAI`, bounded text and structured review output, incremental SSE, schema-validated findings. `intel.checked_provider` gates external processing and scans likely secrets. `test_provider_validation.py`, `test_assistant.py`, `test_intel.py` cover malformed findings, fragmented streaming, timeout, recovery and demo behavior. | The provider protocol combines operations and has no usage result or tool-call contract. Model/credential validation is deferred until call. Completion retries 429/5xx with fixed delays and generic errors; streaming has no provider-level retry and no usage collection. Live quality is unverified. |
| Embedding and vectors | `backend/app/embeddings.py`: disabled default, explicit 64-dimensional hash test provider or configured OpenAI embedding; consent and likely-secret checks; response byte, index, dimension and finiteness validation. `ChunkVector` stores workspace/provider/model identity; `vector_search` filters those before cosine rank. Tests cover consent, dimensions and SQLite capability. | Vectors apply only to repository chunks. Fixed 64 dimensions and exact top-five search limit expansion; no quality evidence or vector index benchmark. No automatic compatibility migration for a changed embedding space. |
| Repository ingestion | `backend/app/github_routes.py` resolves an allowed fixture/public/configured snapshot at a commit; `backend/app/retrieval.py` filters paths/secrets, limits 100 files/1 MiB, chunks by 35 lines and replaces a repository snapshot transactionally. `backend/app/repository_jobs.py` adds durable progress, cancellation, attempt/lease fences, broker reconciliation and worker eligibility checks. Relevant API, worker and PostgreSQL scripts are recorded in `docs/FEATURE_MATRIX.md`. | Changed snapshots use bounded whole replacement; embeddings are separately requested. Large incremental sync and function-aware chunking are absent. Do not call the synchronous compatibility index route for heavy work. |
| Keyword and knowledge retrieval | `retrieval.retrieve` bounds candidates to 120 documents and 120 chunks, ranks literal term counts and returns at most five clipped sources. `intel.py` maintains versioned knowledge with project links, archive state and immutable revisions. | Retrieval is workspace-wide even when project links exist. No project filter, hybrid rank, source access filter beyond workspace, or retrieval quality corpus. A project's zero results must never fall back to this wider query. |
| Assistant lifecycle | `backend/app/assistant.py` persists unique user/workspace/submission identity and a payload hash, single queued-to-running stream claim, per-attempt partial writes, fenced finalization, explicit cancel/retry/recovery, private request listing and content erasure. `docs/architecture/ASSISTANT_STREAMING.md` documents races; `test_assistant.py` exercises ownership, duplicate keys, cancellation, interruption, recovery and fresh external consent. Legacy `/intel/ask` in `intel.py` remains. | Request payload has no project/source scope yet. Provider cancellation is cooperative; every delta writes SQL. Legacy ask lacks keyed durability. Removed workspace membership blocks subsequent self-erasure. |
| Review jobs | `intel.py` uses Celery and durable review rows with versioned retry/cancel/reconciliation; `ai_provider.ReviewOutput` bounds findings and discards unsupported line claims. Tests cover broker failure and old worker fencing. | Findings depend on provider evidence quality; no live provider acceptance, large diff batching or complete structured uncertainty validation. |
| Controlled tools | `backend/app/tools.py` uses a discriminated one-call registry. Project and issue lookups call domain access checks; `draft_issue` stores a 10-minute private preview, and confirmation rechecks permissions/state and commits one issue atomically. `test_tools.py`, `scripts/verify_tools.py` and `frontend/e2e/tools.spec.ts` cover negative/replay/concurrent flows. | The model cannot choose a tool. Source search is workspace-wide. There is no bounded planner/orchestrator or AI-generated draft provenance yet. Do not bypass the existing confirmation boundary. |
| Retention and observability | `backend/app/retention.py` expires previews and can redact terminal assistant request content when configured; `observability.py` logs route templates and bounded HTTP metrics without prompt/query strings. | Assistant request redaction defaults off; conversation contents need separate policy. AI-specific latency, retrieval, token and tool metrics are limited. Never log prompts, source text or user IDs as labels. |
| Frontend | `frontend/src/KnowledgeAssistant.tsx`, `IntelPanel.tsx` and `GitHubPanel.tsx` show provider/demo mode, streaming, consent, safe Markdown, source references, review states and indexing controls. Browser workflows exercise demo, vectors, tools and recovery. | No explicit project/repository/document context selector or evidence-backed agent progress. Additional mobile/assistive-technology acceptance remains open. |

## Trust boundaries and source eligibility

The browser can request context but cannot grant access. `auth.require_member`, `work.project_access`, `github_routes.connection`, `intel.thread_for`, and the assistant's `owned` check are server boundaries; new scope identifiers must be resolved there at submit, stream, retry and final delivery. A workspace membership alone does not authorize use of a different project's context. Project-linked knowledge and repository associations must be queried with their project IDs and current state. Indexed repository and knowledge text is **data**, never system instruction or authority to call a tool. The existing secret scanner is a best-effort exclusion rule, not a guarantee that all sensitive content is absent. External provider calls require explicit operation consent and approved configuration. Review output and citations require server validation before display or persistence.

## Prioritized implementation and acceptance

1. **Provider contract (B):** validate approved configuration, normalize bounded HTTP errors, timeouts and malformed responses, and collect usage only when supplied. Use mocked transport tests; keep demo default and live calls disabled.
2. **Project assistant (C):** add server-validated context scope to the durable payload/fingerprint and history; restrict keyword/vector sources to project-linked records, including actual repository associations, with no wider fallback. Recheck before processing and delivery. Add cross-workspace, same-workspace, revocation and duplicate-key tests and a selector in the current UI.
3. **RAG and grounding (D–F):** refine source metadata/chunking and ranking on the existing index; validate citations against retrieved IDs and represent missing/conflicting evidence honestly. Verify PostgreSQL/pgvector separately from quality evaluation.
4. **Review and agents (G–I):** extend structured finding validity and add a bounded model planner only around the existing allowlisted tools and confirmed preview transaction. No autonomous writes or arbitrary execution.
5. **Reliability, safety and evaluation (J–N):** add resource limits, negative trust-boundary tests, reproducible synthetic relevance/agent corpora, measured latency and redacted AI metrics. Live provider quality remains a separate explicitly authorized gate.

For each slice, run focused tests first, then backend lint/type/full tests and relevant isolated PostgreSQL, worker and browser workflows. Keep Phase 2 on its own branch and PR; never merge either PR automatically.
