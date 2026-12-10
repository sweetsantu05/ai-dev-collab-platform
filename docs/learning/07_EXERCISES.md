# Hands-on exercises

Use an isolated branch and synthetic accounts/data. These are assignments, not claims of completed features. Keep intentional defects in teaching snippets or test fixtures.

| Exercise / difficulty | Files and hints | Expected behavior and acceptance | Suggested verification |
|---|---|---|---|
| Add an authenticated capability field — beginner | `intel.capabilities`, `frontend/src/IntelPanel.tsx`; trace existing fields | Field is typed, accurate and tenant-authorized; unavailable capability never advertises success | API unauthenticated/authorized cases and frontend build |
| Add a bounded input — beginner | `work_schemas.py`; study Title and null handling | Whitespace/length errors are clear; patch omission preserves current data | Boundary-value pytest cases |
| Add a small UI summary — beginner | `Workspace.tsx`; use existing heading/error/loading patterns | Label reflects real API data; no fake totals | Component test and keyboard check |
| Diagnose an incorrect response — beginner | `tests/test_work.py`, `work.list_issues` | Reproduce a filter omission in an isolated fixture; explain response before editing | Failed-first regression that checks actual returned IDs |
| Write a SQL aggregate — beginner | `work_models.py` | Count active synthetic issues per status without exposing other tenants | Compare SQL result to scoped API data |
| Add a due-date filter — intermediate | `work.py`, `work_schemas.py`, `Projects.tsx` | Server filtering precedes pagination; invalid range rejected; filter resets page | API boundaries plus browser page-two filtering |
| Add a notification preference — intermediate | `collab_models.py`, `collab.py`, `CollaborationPanel.tsx`, new migration | Preference persists and prevents only the chosen notice; write/audit stays atomic | Recipient/other-user negative tests |
| Add a cache revision rule — intermediate | `cache.py`, `work.dashboard` | Warm cache changes after relevant mutation; Redis failure still returns SQL truth | Warm-cache test and isolated outage smoke |
| Add a migration — intermediate | `backend/migrations/versions` | Upgrade preserves fixtures; downgrade policy documented; no deployed revision edited | Disposable PostgreSQL upgrade/rollback rehearsal |
| Add an allowlisted read tool — intermediate | `tools.py`, `ToolsPanel.tsx` | Bounded schema, current authorization and safe result; no arbitrary URL/code | Viewer/outsider/oversize tests |
| Improve graph concurrency — advanced | `work.add_dependency`, `verify_transactions.py` | Concurrent opposing edges cannot both commit; no partial audit on rejection | Actual PostgreSQL race, not SQLite-only evidence |
| Improve retrieval ranking — advanced | `retrieval.py`, `tests/test_github_routes.py` | Relevance fixture improves while secret/tenant isolation stays intact | Deterministic ranked corpus; document trade-off |
| Add a provider — advanced | `ai_provider.py`, `intel.checked_provider` | Fixed destination, explicit consent, timeout, bounded response, safe errors | Mock 429/timeout/malformed output; no paid test calls |
| Rehearse worker incident — advanced | `intel.py`, `verify_reconciliation.py` | Separate claim, stale recovery and late completion; show version fence | Synthetic process-loss scenario and durable SQL assertions |
| Optimize one query — advanced | `work.dashboard`, database indexes | Explain measured slow plan; reduce round trips/work without changing authorization | EXPLAIN before/after and full result equivalence |
| Controlled deployment — advanced | Compose, nginx, CI, backup guide | Roll forward/back with database compatibility, health checks and preserved data | Disposable stack, failed-readiness case and restore rehearsal |

For each exercise, write down the expected failure before coding. Ask a reviewer to inspect permission predicates and transaction boundaries. The existing tests and architecture notes are partial solution references; do not copy a new feature without understanding why its negative cases matter.
