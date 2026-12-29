# System architecture

DevCollab is a modular monolith. FastAPI modules share one SQLAlchemy transaction layer and PostgreSQL schema. This keeps permission checks and atomic writes understandable while deployment separates API requests, Celery workers and the scheduler. React uses server data through TanStack Query. Nginx serves the built SPA and proxies REST/WebSocket traffic.

```mermaid
flowchart LR
  Browser[React browser] --> Edge[Nginx]
  Edge --> API[FastAPI modules]
  API --> SQL[(PostgreSQL + pgvector)]
  API --> Cache[(Redis: disposable cache)]
  API --> Broker[RabbitMQ]
  Broker --> Worker[Celery worker]
  Beat[Celery beat] --> Broker
  Worker --> SQL
  Worker --> SMTP[Configured TLS SMTP]
  Worker --> Provider[Demo or configured AI]
  API --> GitHub[Fixed GitHub API]
  API --> Provider
  Prom[Prometheus] --> API
  Grafana --> Prom
```

`backend/app/auth.py` owns identity and membership. `work.py` owns projects, issues and sprints. `collab.py`/`collab_socket.py` own persistent discussion and live notice revision signals. The notice socket sends only an authorized recipient's revision, visible total and unread count; the browser fetches the scoped durable inbox after a change. `mail_outbox.py` holds encrypted transactional messages in SQL and lets a separate worker deliver them over TLS. `intel.py`, `retrieval.py`, `embeddings.py`, `github_routes.py` and `pr_intelligence.py` own review, knowledge, authorized source retrieval and bounded PR drafts. `tools.py` exposes the deliberately narrow write boundary. `main.py` assembles routes/middleware; migrations own schema creation.

Redis is not the source of truth. RabbitMQ delivery does not prove a SQL job completed. The scheduler reconciles durable stale records. Conversation ownership and workspace membership remain SQL checks, even on WebSocket reconnect and tool confirmation. See the focused lifecycle documents for details.

Repository indexing uses fenced durable jobs and bounded incremental snapshot replacement; it is not a large-repository ingestion pipeline. Telemetry is logs/metrics, without distributed tracing. Shared-schema tenancy requires disciplined predicates; there is no RLS deployment claim.
