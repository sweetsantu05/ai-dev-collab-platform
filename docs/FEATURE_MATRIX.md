# Milestone acceptance

Reconciled at checkpoint 72b5686 from source and recorded executed checks. A partial status does not certify every requirement in that milestone.

| Milestone | Scope | Status | Evidence and remaining acceptance |
|---|---|---|---|
|1|Environment preflight, repository initialization, AGENTS.md, concise requirements, monorepo structure and dependency setup.|PARTIALLY_VERIFIED|Checkout/dependencies exist; preflight report incomplete.|
|2|FastAPI foundation, configuration, database connection, initial migrations, error handling, health checks and testing foundation.|PARTIALLY_VERIFIED|SQLite migration roundtrip test; recorded PostgreSQL upgrade; health endpoints. Failure coverage incomplete.|
|3|Authentication, secure sessions, user profiles and relevant backend/frontend tests.|PARTIALLY_VERIFIED|test_identity.py covers rotation/replay/logout/reset/profile; recovery/reset/verify UI added with two form tests; password/session controls and account browser flow pass; real delivery, concurrency and complete recovery success E2E pending.|
|4|Workspace management, RBAC, tenant isolation, workspace switching and negative authorization tests.|PARTIALLY_VERIFIED|Identity and work tests cover tenant checks and invitations; six role-matrix/ownership tests pass and management controls added; concurrent ownership changes pending.|
|5|Responsive application shell, navigation, themes, typed API client, form components and frontend foundations.|PARTIALLY_VERIFIED|Chromium 390px flow and production build; full keyboard/theme coverage pending.|
|6|Projects, issues, task comments, assignments and end-to-end persistence.|PARTIALLY_VERIFIED|test_work.py and Chromium verify create/assign/comment/persistence; project/issue archive and readonly regression pass; editing metadata UI added; broader browser edge coverage pending.|
|7|Kanban, backlog, filtering, sprint management and actual dashboard data.|PARTIALLY_VERIFIED|Sprint completion regression; persistent board move E2E. browser rollback and persistent reorder pass; type/label/assignee filters added; pagination and precision rebalancing pending.|
|8|Redis, RabbitMQ, Celery, durable job state and failure handling.|PARTIALLY_VERIFIED|verify_worker.py recorded real RabbitMQ/Celery delivery; broker-failure regression. Redis dashboard cache/invalidation/outage tests and runtime TTL smoke pass; bounded scheduler recovery and real abandoned-state recovery smoke pass; actual OS-killed worker acceptance pending.|
|9|AI provider abstraction, deterministic demo mode and complete asynchronous AI code review workflow.|PARTIALLY_VERIFIED|test_intel.py and Chromium review/resolve flow; demo provider; retry/cancel controls and versioned retry tests added; paid provider and browser cancellation/crash recovery acceptance pending.|
|10|Core Docker configuration, CI, README and working local startup instructions.|PARTIALLY_VERIFIED|API image and Compose dependencies tested; fresh Compose stack and browser flow passed; actionlint passed, remote CI unverified.|
|11|Real-time messaging, presence and WebSocket authorization.|IMPLEMENTED|collab_socket.py and useChannelLive.ts exist; Five socket tests pass for presence/revision/reconnect and malformed auth; revoked-session/nested tenant checks pass; active membership revocation and two-browser exchange/reload pass; forced network recovery/presence expiry coverage pending.|
|12|Notifications and activity history.|IMPLEMENTED|collab.py and CollaborationPanel.tsx implement notifications/activity; API preference/recipient/idempotency tests and two-browser unread/read persistence pass; complete event coverage pending.|
|13|GitHub integration and synthetic test fixtures.|PARTIALLY_VERIFIED|test_github_routes.py validates fixture browsing and scoping. Private credentials/OAuth absent.|
|14|Repository indexing and search.|PARTIALLY_VERIFIED|Bounded branch snapshot UI, keyword search, reindex and disconnect cleanup tested at API/browser levels; long-running job progress and large-repository incremental ingestion incomplete.|
|15|Embeddings, pgvector and RAG with source references.|PARTIALLY_VERIFIED|Actual pgvector generation/distance/model/tenant/cleanup and vector-grounded demo answer pass runtime/browser checks. Deterministic test provider labeled; real paid provider quality/integration unverified.|
|16|AI developer assistant and knowledge base.|PARTIALLY_VERIFIED|Document edit/archive and private conversations connected; grounding/privacy API tests, Markdown safety test and browser history/delete flow pass. Streaming, rich version history and retry idempotency incomplete.|
|17|Global search, command palette and analytics.|IN_PROGRESS|Workspace search API/dashboard exist; command palette missing and analytics tests incomplete.|
|18|Premium visual refinement, responsive design and accessibility.|IN_PROGRESS|Responsive theme styles and core browser flow; broad accessibility/responsive audit pending.|
|19|Controlled AI tools and agent workflows.|NOT_STARTED|No controlled tool registry.|
|20|Advanced reliability, job reconciliation and operational diagnostics.|IN_PROGRESS|bounded beat reconciliation, attempt fencing, simulated exit and real scheduled abandoned-state recovery tested; OS-kill verification pending.|
|21|Prometheus, Grafana and sample alerting.|IMPLEMENTED|observability.py, Prometheus/Grafana configs exist; monitoring runtime untested.|
|22|Performance optimization and expanded security validation.|IN_PROGRESS|Auth/tenant negative tests exist; expanded security/performance audit pending.|
|23|Expanded automated testing, E2E regression and defect remediation.|IN_PROGRESS|Regression suites expanded; latest evidence in DEVELOPMENT_PROGRESS.md; 4 frontend tests and 3 browser scenarios; broader regression coverage pending.|
|24|Production deployment preparation and detailed learning documentation.|NOT_STARTED|Full production preparation and learning handbook missing.|
|25|Interview handbook, code walkthroughs, exercises, resume guidance and final demonstration.|NOT_STARTED|Interview handbook and final demonstration incomplete.|
