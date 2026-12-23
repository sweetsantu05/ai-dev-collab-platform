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
  Worker --> Provider[Demo or configured AI]
  API --> GitHub[Fixed GitHub API]
  API --> Provider
  Prom[Prometheus] --> API
  Grafana --> Prom
```

`backend/app/auth.py` owns identity and membership. `work.py` owns projects, issues and sprints. `collab.py`/`collab_socket.py` own persistent discussion and ephemeral presence. `intel.py`, `retrieval.py`, `embeddings.py` and `github_routes.py` own review, knowledge and source retrieval. `tools.py` exposes the deliberately narrow write boundary. `main.py` assembles routes/middleware; migrations own schema creation.

Redis is not the source of truth. RabbitMQ delivery does not prove a SQL job completed. The scheduler reconciles durable stale records. Conversation ownership and workspace membership remain SQL checks, even on WebSocket reconnect and tool confirmation. See the focused lifecycle documents for details.

The current indexing path is synchronous and bounded; it is not a large-repository ingestion pipeline. Telemetry is logs/metrics, without distributed tracing. Shared-schema tenancy requires disciplined predicates; there is no RLS deployment claim.
