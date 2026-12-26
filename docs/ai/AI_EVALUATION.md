# Synthetic AI evaluation

Run the deterministic corpus from the locked backend environment:

```sh
cd backend
uv sync --frozen
uv run pytest -q -s tests/test_ai_evaluation.py
```

`backend/evaluation/corpus.json` supplies two indexed synthetic repository files, six knowledge documents, nine search questions and three tool-selection tasks. The test builds fresh SQLite databases and workspaces through the real API, indexes the repository snapshot through the existing ingestion function, then invokes the controlled demo agent. No external provider, credentials, paid calls or real customer data are used. The full backend test suite runs this case as part of CI.

The corpus covers code comprehension, repository navigation, architecture, knowledge, project-specific and ambiguous questions, an unanswerable question, an indirect prompt-injection document, an unrelated workspace, and a project from another workspace. Expected source IDs are defined by corpus keys. Every result is checked for a five-source bound and unauthorized source exclusion. The prompt-injection result remains a search; no issue is created. A draft tool task must return a private preview. An outsider's workspace request is hidden with 404. Citation checks map demo bracket numbers to the returned source IDs and reject an out-of-range reference. The demo's no-source response must state that supporting material is missing.

For each answerable case, recall@5 is the fraction of expected relevant sources returned, precision@5 is relevant results divided by returned results, and MRR@5 uses the first relevant rank. The harness also records tool-selection accuracy and p95 API latency across nine local TestClient requests. It enforces recall@5 = 1, mean precision@5 ≥ 0.75 and MRR@5 ≥ 0.9 for this fixed corpus. A local run on 25 December 2026 measured **recall@5 1.000, precision@5 0.958, MRR@5 1.000, tool selection 3/3, p95 API latency 51.5 ms**. Latency varies by host and is informational, not a production service-level claim.

This is **A: deterministic infrastructure verification**. Mocked provider contract tests in `tests/test_provider_validation.py`, citation tests in `tests/test_citations.py`, and durable assistant tests in `tests/test_assistant.py` form **B: mocked provider and failure verification**; they cover malformed output, timeout/cancellation, idempotency, recovery and consent without calling a model. Existing PostgreSQL/pgvector, worker and browser integration checks remain separate gates. Retrieval metrics here are for the demo keyword path on a small synthetic corpus and do not prove semantic ranking, factual correctness or real model intelligence. The simple citation check establishes reference validity, not whether a statement is supported by its cited text. The prompt-injection case establishes the tool boundary for one fixture, not universal resistance.

**C: optional live provider quality evaluation is pending.** It requires an approved provider/model, synthetic-only staging data, test credentials, explicit spending authorization, configured per-request external consent and a recorded budget. Re-run the same questions against that environment, inspect answer support and source attribution manually, measure latency/token usage from actual provider responses, and compare against a reviewed quality rubric. Do not substitute deterministic demo scores for this gate.
