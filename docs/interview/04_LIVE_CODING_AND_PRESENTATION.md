# Live coding and architecture presentation

Choose a modification small enough to finish with a negative test. Suggested tasks: add a due-date filter before pagination; add a read-only capability field; add a safe notification preference; write a stale-version test; improve an accessible label; reject a malformed provider fixture. Use the exercise handbook for files and acceptance criteria.

During coding: state the contract, identify authorization/commit owner, write a failing behavioral case, implement the smallest coherent change, run targeted checks, explain what remains unverified. Do not disable security or replace real persistence with a mock to make the screen look successful.

DSA practice grounded in source:

1. Given directed dependency edges and a proposed edge, detect a cycle using a visited set. Trace three nodes and state O(V+E) traversal cost. Discuss how concurrent SQL changes alter correctness.
2. Insert an issue between two stored positions. Explain float precision exhaustion and atomic rebalance; do not claim infinite unique fractions.
3. Rank three tokenized passages using a specified overlap score. Distinguish that exercise from the exact implemented scoring function and from BM25.
4. Compare two normalized vectors by cosine similarity. Reject invalid dimensions/nonfinite values before arithmetic.
5. Implement stable pagination over `(position,id)` and explain how changes between requests affect offset versus keyset semantics. This is a proposed extension, not current implementation.

Architecture presentation outline: product problem → trust boundaries → one request sequence → durable model/transaction → background failure timeline → retrieval/source/tool safety → actual test evidence → known gaps and measured next steps. Use the checked-in Mermaid diagrams; do not add fashionable services absent from the code.

A defensible answer to “What would you improve next?” names a concrete current limit, a metric or failing case that motivates change, and a safe migration/test plan. Example: bounded synchronous indexing limits larger repositories; a future durable indexing job would need cancellation, progress, immutable source identity, retry fencing and tenant-scoped cleanup. It is not enough to say “use microservices.”
