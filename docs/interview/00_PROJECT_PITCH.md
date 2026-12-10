# Honest project pitches

Adapt these only after studying/running the code. The application was built with AI assistance; do not imply independent authorship or production impact you cannot substantiate. Replace “I implemented” with “I studied and extended” until you have made and verified the corresponding change yourself.

**30 seconds:** “DevCollab AI is a full-stack developer workspace with issue planning, team messaging and source-grounded AI workflows. Its default providers are deterministic demonstrations. I use it to study tenant authorization, concurrent updates and reliable background processing, with tests against PostgreSQL, RabbitMQ and a real browser.”

**60 seconds:** Add: “The React client talks to a FastAPI modular monolith. PostgreSQL owns durable state; Redis caches dashboard reads; Celery consumes review jobs from RabbitMQ. Every resource is scoped by current membership. Version checks reject stale edits, and cancelled/retried AI work is fenced so late results cannot overwrite a newer attempt. Fixture GitHub data and paid-provider limitations are clearly labeled.”

**Two minutes:** Walk through creating an issue: form → validated API → live session/membership → locked project → number allocation, issue and audit transaction → cache invalidation. Explain a concrete negative case: two same-version moves produce one success and one conflict in the PostgreSQL smoke. Then show source citations and the controlled issue preview that cannot write until explicit confirmation. Finish with one actual limitation, such as absent OAuth/large async indexing or unverified live provider quality.

**Five-minute architecture walkthrough:** Spend one minute on product and data ownership, one on authentication/tenant ancestry, one on SQL concurrency and jobs, one on React/retrieval/tool boundaries, and one on evidence/trade-offs. Use SYSTEM_ARCHITECTURE.md and DATABASE_DESIGN.md. Show a real test and a current matrix gap rather than listing every framework.

For a system-design discussion, state constraints before proposing scale: bounded source snapshots, shared-schema tenancy, SQL-polled socket snapshots and exact vector search. Explain what measurement would justify pub/sub, keyset pagination, a transactional outbox or approximate vector indexes. Do not claim those are implemented.

## Resume examples

Use only claims you can demonstrate:
- “Extended a React/FastAPI collaboration application with versioned issue updates and tested tenant authorization.”
- “Verified PostgreSQL concurrent issue allocation and atomic tool confirmation using independent API requests.”
- “Built deterministic tests for provider output validation and source-cited retrieval without paid model calls.”

Do not write invented revenue, user count, latency improvements or uptime. State the actual role of AI assistance when asked. A strong explanation of a real defect you reproduced and fixed is more credible than an unsupported production claim.
