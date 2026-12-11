# Recorded test results

Results certify their stated scope, not all SPEC acceptance. Chronological detail remains in DEVELOPMENT_PROGRESS.md.

| Checkpoint | Observed evidence |
|---|---|
|de3a3fb starting baseline|69 backend tests; Ruff/mypy; five frontend tests; production build; nine Docker browser cases; PostgreSQL concurrency and isolated logical restore. Actions48539612907 backend/frontend/integration green.|
|31a364d assistant streaming|75 backend tests; five frontend tests/build; ten-case Docker suite plus lost-response scenario; PostgreSQL concurrent request/stream claims. Actions48725336680 green.|
|f9ce5b5 audit/review|Six frontend tests/build; review language/context persistence browser; actual PostgreSQL ownership and refresh replay races. Actions48726689300 green.|
|5f60166 P0 reliability|75 backend tests, six frontend tests/build/type/lint; actual dedicated-worker SIGKILL followed by scheduled broker recovery; full sprint/progress/mobile scenario. Actions48727913123 green.|
|1efb905 assistant recovery/privacy|83 backend tests(27.23s), six frontend tests/build, Ruff/mypy; all14 Docker Chromium workflows(28.8s) before final consent/history changes; four current targeted workflows pass(10.5s). Actual PostgreSQL concurrent submit/delete cleanup and stream claims pass. Actions48732800786 backend/frontend/integration and browser step are green; configured collection contains14 cases. Managed403 blocks raw log download. Recovered source independently reran83 backend tests(40.26s), six frontend tests and build.|
|c0532b2 reconnect acceptance|86 backend tests(78.05s), Ruff/mypy; nine frontend tests/build; targeted two-browser Docker interruption/catch-up/revocation passes(10.7s). Actions48750541903 backend/frontend/integration green.|
|38a5249 private channels|90 backend tests(61.44s), Ruff/mypy22 modules, ten frontend tests/build, migration privacy rollback guard, actual PG concurrent grants/blocked-writer denial, actionlint and current Docker grant/revoke/reconnect browser(19.2s) pass. Actions48752164118 backend/frontend/integration green.|
|e73405d channel read state|91 backend tests(56.96s), Ruff/mypy22 modules, ten frontend tests/build; actual PG grant/revoke/read-cursor/workspace-removal races; all14 current rebuilt Docker Chromium workflows(45.8s) pass. Actions48753220221 backend/frontend/integration green, including service races, isolated restore, configured14-case browser step and monitoring.|

Local browser engine is installed Chromium156; GitHub runs Playwright's bundled browser. Matching bundled download is blocked locally by managed403, while remote execution works. Waiting for a fresh registration window avoided legitimate repeated-suite throttling without changing the policy.

Provider tests mock fragmented external SSE, missing completion marker, malformed findings and embedding shape/finiteness; no paid calls. Deterministic demo vectors certify plumbing, not semantic relevance. Per-generator closure tests and a lost committed HTTP response cover separate interruption boundaries; the actual OS-kill smoke applies to a dedicated review worker only.

Earlier security coverage was85% (2322 statements,341 missed); no current91-test coverage percentage is asserted. Python67-distribution and npm production audits previously reported no known vulnerabilities; Gitleaks staged/history scans passed. These historical audit results age and do not prove vulnerability absence.

Local Prometheus scrape/config/provisioning passed but Grafana datasource received upstream403. Remote integration monitoring is green. A private logical restore rehearsal succeeded in a separate target with matching selected counts/migration/vector extension; off-host/PITR production recovery and RPO/RTO remain unverified.

DevCollab Liquid foundation:91 backend(53.65s), ten frontend, production build and all14 Docker browser workflows(51.1s) pass.34 sampled visual cases have zero axe findings/overflow/page errors; three manually reviewed component baselines compare successfully on Linux/Chromium156. See UI_UX_PROGRESS.md for bounded performance measurements and remaining visual acceptance.
