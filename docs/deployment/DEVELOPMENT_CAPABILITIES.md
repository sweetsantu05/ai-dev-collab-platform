# Development mode capabilities

This matrix describes the checked-in runtime defaults, not a claim about a provider or service that was not configured. Native startup uses SQLite and the API process; full infrastructure uses the existing Compose PostgreSQL/pgvector, Redis, RabbitMQ and Celery services. Both default to deterministic demo AI and disabled embeddings.

| Capability | Native development | Full infrastructure |
|---|---|---|
| Authentication, sessions and account recovery | Available on SQLite; captured mail needs an explicit local capture directory | Available on PostgreSQL; real mail delivery is not automatically configured |
| Workspaces, roles, projects, issues, board and sprints | Available | Available |
| Team channels, private-channel access and notifications | Available with the same database authorization checks | Available with the same authorization checks |
| Knowledge documents, global search and analytics | Available with keyword search | Available with keyword search; Redis can cache dashboard reads |
| Synthetic repository fixtures and keyword indexing | Available; indexing jobs run in-process and lack worker crash recovery | Available with durable queued worker processing and reconciliation |
| GitHub public reads, connected private reads and webhooks | Public reads available; private access and webhooks require explicit credentials and reachable callback | Same credential and callback requirements; worker handles queued deliveries |
| Demo AI assistant, code review and controlled tool previews | Available with deterministic local rules and explicit confirmation | Available with deterministic local rules and explicit confirmation |
| Live OpenAI assistant and external embeddings | Only when keys, model, consent and budgets are explicitly configured; external embeddings do not enable SQLite vectors | Same opt-in requirements; PostgreSQL vectors can be used when a supported embedding provider is configured |
| RAG citations and retrieval | Keyword grounded citations available; no semantic vector search | Keyword grounded citations by default; pgvector retrieval available when embeddings are configured and indexed |
| Redis cache | Not required; cache-aside paths fall back to database reads | Available for configured reads; outage falls back to authorized database reads |
| RabbitMQ and Celery worker | Unavailable; `INTEL_JOB_MODE=local` runs bounded work in the API process and is not crash durable | Available; `INTEL_JOB_MODE=celery` dispatches worker jobs with durable database state |
| Monitoring | API metrics exist, but no bundled local Prometheus/Grafana | Optional `monitoring` Compose profile |

The native launcher rejects `INTEL_JOB_MODE=celery` without the full infrastructure and rejects unconfigured external AI or embedding providers before startup. A deterministic demo embedding provider is a test fixture, not a semantic model. The application continues to use the same business logic and authorization boundaries in both modes. Production has separate security requirements and must use PostgreSQL.
