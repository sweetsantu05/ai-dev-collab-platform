# Developer startup failure coverage

| Case | Evidence | Outcome |
|---|---|---|
| Unsupported Python, Node and low disk | Focused doctor/launcher unit tests | Incompatible versions and disk below 1 GiB fail with actions; 1–3 GiB warns |
| Missing uv, Node, npm or project dependency tree | Focused unit tests and read-only doctor | Required native tools fail; incomplete locked install asks for explicit retry |
| Port conflict and invalid port | Socket-backed doctor unit test and launcher validation | Conflict reports a safe alternate-port action |
| Missing/invalid private configuration | Isolated profile and native validation tests | No private file overwrite; invalid settings stop before backend boot |
| Missing SQLite, pending revision, incomplete schema and backup | Isolated SQLite tests plus two Linux Cloud startup smokes | Fresh file migrates; pending revision backs up and preserves synthetic data; current revision skips backup |
| Failed migration with private output | Mocked subprocess failure | Safe category is shown; raw URL/token-like output is withheld |
| Backend readiness timeout and frontend early exit | Mocked process and HTTP tests | Bounded actionable failure; launcher cleanup path remains active |
| Graceful stop, repeated start, restart and stale record | Real Linux Cloud launcher smokes and isolated state tests | Only owned children receive stop; dead record removed without killing a PID; live unresponsive record preserved |
| Path containing spaces | SQLite backup and startup smokes | SQLite backup and migration work with spaced paths on Linux Cloud |
| Shareable report redaction | Isolated test and real report with sentinel secret | Sentinel absent from JSON report |
| Docker startup, frontend health and worker readiness | Linux Cloud Compose smoke with temporary BuildKit CA secret | Backend/frontend ready, worker ping succeeds, project stop preserves named volumes |

The focused suite passes 25 tests on Linux Cloud. This is failure-path coverage, not a Windows laptop result. The Windows CI job will execute PowerShell wrappers, locked installs, migration, HTTP readiness and shutdown on a hosted Windows runner after it is pushed. It cannot verify organizational application-control policy or the user's physical machine.
