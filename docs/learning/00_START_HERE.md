# Learn DevCollab from the working code

This project was built with AI assistance. Run, inspect and modify a feature before presenting it as your own engineering experience. Read the feature matrix first: fixtures, partial implementations and unverified external integrations are labeled deliberately.

Use this order:

1. [Python and types](01_PYTHON_AND_TYPES.md): values, collections, functions, exceptions, objects and validation.
2. [HTTP, FastAPI and transactions](02_API_AND_DATABASE.md): trace one issue mutation through the database.
3. [Identity and tenancy](03_IDENTITY_AND_SECURITY.md): distinguish signed identity from authorization.
4. [Caching, jobs and sockets](04_DISTRIBUTED_STATE.md): reason about time, retries and failures.
5. [React and TypeScript](05_FRONTEND.md): server state, forms, query keys and rollback.
6. [AI and retrieval](KNOWLEDGE_AND_RETRIEVAL.md): read actual citations and provider boundaries.
7. [Algorithms](06_ALGORITHMS.md): dry-run graphs, ranking and ordering.
8. [Operations](../deployment/LOCAL_SETUP_LINUX.md), [exercises](07_EXERCISES.md) and [interviews](../interview/00_PROJECT_PITCH.md).

For each chapter: run the referenced test; draw the data flow from memory; explain the failure case; make one change on your own branch; add a behavioral test. Do not start with microservices or a new AI SDK. First understand who owns each database commit and which server-side check enforces the tenant boundary.

Continue with the [actual code walkthrough](08_CODE_WALKTHROUGH.md) and [operations fundamentals](09_OPERATIONS.md).

A four-week learning route: week one Python/HTTP and a small API change; week two SQL/auth and an authorization test; week three React/optimistic state and a browser regression; week four worker/retrieval/deployment and a measured incident exercise. Adjust pacing to what you can explain without reading the handbook.

For the current release workflows, read [notifications, durable indexing, analytics, and interview prompts](RELEASE_WORKFLOWS.md).

Read the [release engineering case studies](RELEASE_ENGINEERING_CASES.md) after the identity, SQL and operations chapters. They trace private channel recovery, direct project repository links, and a database failure rehearsal to the actual implementation and test evidence.
