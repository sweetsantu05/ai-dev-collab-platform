# Test matrix

| Concern | Automated location | Remaining gap |
|---|---|---|
| Identity/rotation/replay/password/session/CSRF | `test_identity.py`, account browser | Real mail and broader concurrent token races |
| Role/ownership/tenant ancestry | `test_roles.py`, work/collaboration/intel/tool tests, transaction smoke | Concurrent ownership-transfer acceptance |
| Planning/versions/graphs/sprints | `test_work.py`, `test_board_ordering.py`, workspace/pagination browser, PostgreSQL transaction smoke | Larger-scale performance and full pointer/touch audit |
| Reviews/recovery/provider validation | `test_intel.py`, `test_provider_validation.py`, worker/reconciliation smoke | OS-killed in-flight worker, paid provider integration |
| Collaboration/notifications/sockets | `test_collaboration.py`, two-browser collaboration | Forced network-loss reconnect/lease-expiry acceptance |
| Knowledge/assistant/privacy | `test_knowledge.py`, knowledge browser | Streaming/version history and retry idempotency |
| GitHub/snapshots/webhooks | `test_github_routes.py`, `test_github_integration.py`, repository browser | OAuth/live private access/large async indexing |
| Vectors/model isolation/grounding | `test_embeddings.py`, verify_vectors.py, vector browser | Real semantic quality and load |
| Tool confirmation/permissions/races | `test_tools.py`, verify_tools.py, tool browser | Autonomous model selection intentionally absent |
| Search/deep links/keyboard/accessibility | `test_search.py`, search browser | All-page assistive-technology audit |
| Limits/safe errors/metrics/logging | `test_http_security.py`, monitoring/outage scripts | Penetration/load testing, managed Grafana datasource blocker |
| Schema/restore | `test_migrations.py`, PostgreSQL startup, verify_backup_restore.py | Production off-host encrypted/PITR recovery |

Backend test paths are relative to `backend/tests`, browser paths to `frontend/e2e`, service scripts to `scripts`. Consult TEST_RESULTS.md and chronological progress for executed outcomes; a test's existence is not proof it passed on the current commit.
