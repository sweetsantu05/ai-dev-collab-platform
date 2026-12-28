# Hosted Windows native smoke

The `windows-native` job in `.github/workflows/checks.yml` is scoped to native development. It sets up Python 3.12 and Node.js 24, installs uv, synchronizes `backend/uv.lock`, installs `frontend/package-lock.json` with `npm.cmd ci`, runs focused DX tests and builds the frontend. It then uses Windows PowerShell to initialize a private native profile, run the PowerShell doctor, start the real launcher against a temporary SQLite database whose path contains spaces, wait for backend readiness and frontend HTTP 200, check status, stop through the launcher wrapper, and verify the database/schema remain. It writes a sanitized diagnostic report. PostgreSQL, RabbitMQ, pgvector and container-heavy acceptance remain in the existing Linux integration job.

The job runs on a hosted Windows runner. Its exact-SHA results verify only that runner, not the user's physical Windows 11 laptop or organizational application-control policies. Record each result in `docs/RESUME_WORK.md`; preserve useful annotations without weakening security controls.

At `19b8200`, the first hosted job failed during action resolution, before executing Windows commands: its `actions/setup-node` pin was unresolvable. The pin now matches the successful frontend job. Windows runtime verification is pending the next exact-SHA run.

At `dd4f3f1`, the sanitized annotation identified the actual doctor failure: `py.exe -3` selected Python 3.15.3 despite setup-python putting 3.12 on PATH. PowerShell wrappers now resolve a supported `python.exe` first, then explicit supported `py.exe` versions. The next hosted run must verify the fix, launcher lifecycle and schema preservation; this is not a laptop result.

The hosted `windows-native` job passed on exact SHA `5754e2623e355c78f314a4d143b73aab14c49d23` in push run `52209121857`. This covered the defined dependency, migration, HTTP, status, stop and preserved-schema workflow on the GitHub runner. Physical Windows 11 hardware and organization policy restrictions were not tested.
