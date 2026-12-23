# Background processing

Read `intel.submit`, `schedule_review`, `process_review`, `close_job`, `reconcile_reviews` and migrations 030/060. The API persists review state before broker dispatch. Compose uses RabbitMQ and Celery; native development can use an in-process background mode. The mode must be identified when interpreting tests.

Durable states are queued, running, completed, failed and cancelled. Worker claim is a conditional SQL update. Finalization checks the attempt version, so a late response cannot overwrite cancellation or a newer retry. Manual retry validates the current version and external-processing consent again. Provider failures produce safe errors; raw provider text/credentials are not included.

Celery beat requests reconciliation every minute. Records stale beyond three minutes are redispatched with version fencing. Three automatic recoveries are allowed before the record fails; an explicit retry starts a new budget. This is a bounded recovery policy, not unlimited retry or exactly-once execution. A dispatch can fail after SQL commit, and a worker can die after receiving a message; SQL status lets the reconciler repair abandoned work.

`scripts/verify_worker.py` exercises real broker/worker execution; `verify_reconciliation.py` seeds abandoned synthetic state and waits for the actual scheduler. scripts/verify_worker_termination.py now verifies an actual SIGKILL of a dedicated fixture worker during a delayed demo review, followed by scheduled real-broker recovery. The normal worker is preserved; only the fixture stale timestamp is advanced. This is distinct from a mocked exception and does not certify all operational kill/load cases. Never retry a non-idempotent external side effect without a distinct idempotency design.
