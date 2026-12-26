# AI observability

The authenticated `/metrics` export now includes bounded AI measurements alongside existing route-template HTTP request counts/latency and durable review gauges:

| Metric | Meaning |
|---|---|
| `devcollab_assistant_requests` | SQL count of queued, running, completed, failed, interrupted and cancelled durable requests at scrape time |
| `devcollab_ai_retrieval_seconds` | Keyword, vector and hybrid latency by workspace, project, repository or selected-document scope |
| `devcollab_ai_agent_planner_seconds` | One provider proposal duration by configured provider |
| `devcollab_ai_agent_invocations_total` | One-step agent success, rejected proposal or provider error counts |
| `devcollab_ai_tool_confirmations_total` | Created, replayed, expired, unavailable or conflicting preview confirmations |
| `devcollab_ai_provider_seconds` | Configured OpenAI completion and stream duration, including failed/cancelled calls |
| `devcollab_ai_embedding_job_seconds` | Synchronous repository embedding operation duration |

Hybrid retrieval records its total duration and its keyword/vector components. These samples are therefore **not additive request counts**. Histograms include failures because a slow failed call still consumes capacity. Agent counters record rejected schema/scope/tool authorization, while HTTP status metrics cover consent and membership failures before the planner. Confirmation permission failures likewise appear in route-template HTTP metrics. Provider token usage remains unavailable; no token count or cost is invented.

Labels are fixed enums for mode, scope, provider, outcome and durable status. Prompts, source text, project/workspace IDs, user IDs, model names and query strings are excluded. The existing metrics bearer token is required; keep it outside source control and restrict scrape access. `backend/tests/test_ai_evaluation.py` runs synthetic API retrieval and agent requests, scrapes `/metrics` with a synthetic token, checks expected samples, and verifies that its query and IDs are absent. Provider contract tests check a completed OpenAI timing sample with mocked transport. No paid call is made.

For troubleshooting, compare `devcollab_http_requests_total` on the assistant or agent route with its latency histogram, then inspect the fixed-outcome agent and retrieval series. A growing `devcollab_assistant_requests{status="running"}` count may indicate a blocked stream; check attempt state and worker/broker health before retrying. `failed` and `interrupted` counts identify durable work needing explicit recovery. Rising `provider_error` calls with high `devcollab_ai_agent_planner_seconds` suggest upstream latency or configuration. `expired` confirmations mean a fresh private preview is needed. Existing Prometheus/Grafana service verification is documented in `scripts/verify_monitoring.py`; the new series are exercised by synthetic API tests, while production load and alert thresholds remain to be measured.
