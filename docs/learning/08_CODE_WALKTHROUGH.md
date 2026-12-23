# Guided code walkthrough

Read one flow at a time with a debugger and synthetic data. The referenced symbols are in the current repository; verify line numbers locally because they change between commits.

## An issue create and a tool-confirmed create

Start `frontend/src/Projects.tsx`: the form passes values to `useWrite`, which calls `api.request` with JSON/bearer headers. Follow `backend/app/work.py:create_issue`: `project_access` checks workspace membership, nested project and write role, then locks the project. `persist_issue` validates related resources, increments the database number, constructs Issue and stages activity. The endpoint commits.

Then read `tools.py:confirm`. It checks preview author/workspace/expiry and current project permission, conditionally claims the preview, calls the same `persist_issue`, stores the resulting issue identity and stages tool activity. A single commit owns all effects. Two confirmation requests cannot independently commit two issues for one preview. Dry-run a failure after the claim but before commit: rollback must undo both claim and issue. The PostgreSQL tool smoke checks concurrent results and audit count.

## A board movement

`Board.move` captures the current paginated query cache and displays a predicted move. `work.move_issue` loads actual lane order under the project lock, validates version/anchor/transition, computes position, and rebalances if there is no safe float gap. Affected neighbor versions advance when rebalanced. Activity and card state commit together. Failure rolls the client back and refetches. The optimistic prediction is not the database's ordering authority.

## A session refresh

`api.refresh` shares a pending promise among concurrent callers. `auth.refresh` requires CSRF controls, hashes the opaque cookie, finds its record, locks the login session and conditionally consumes the unused refresh record. It issues a new access token/refresh cookie. A replay revokes the session. `authenticated` checks SQL revocation for later API calls; `cancelRefresh` prevents a late browser refresh restoring a logged-out user. Follow errors without printing actual cookies/tokens.

## A cancelled review with a late worker

`intel.submit` writes queued review state and dispatches. `process_review` conditionally claims the queued attempt and saves the version it owns. Cancellation updates status/version; retry creates newer queued intent. `close_job` includes the original attempt version in its update. A late old completion affects zero rows and must not overwrite the current attempt. `reconcile_reviews` recovers bounded stale records from durable state. A mock provider exception is not an OS-kill test; the matrix keeps that distinction.

## A grounded answer

`KnowledgeAssistant` creates a private `AssistantRequest` in `assistant.submit`, then consumes `assistant.stream`. The unique scoped key and payload fingerprint identify one intention. `generate` retrieves authorized sources and streams actual provider deltas (or explicitly labeled demo chunks), saving partial output with short transactions. Final completion uses an attempt/status fence and commits one conversation append with request completion. Cancellation and retry invalidate older attempts. Recovery checks the durable record when HTTP delivery was lost. Conversation deletion clears related request input/partials and retains an identity tombstone; retries cannot recreate erased work.

`intel.ask` remains a legacy nonstreaming route and has no request-key contract. Do not describe its optimistic conversation update as deduplicated provider billing. The modern streaming interface prevents duplicate successful key consumption; an explicit new attempt may make another provider call after failure.

## A live channel

`CollaborationPanel` persists a message through REST. The channel socket first authenticates a bounded bearer frame. `snapshot` rechecks current SQL identity/channel and publishes revision/presence. `useChannelLive` invalidates server queries, so the other browser reads committed messages. On abrupt disconnect, lease expiry is the fallback when cleanup cannot run. Think separately about persistent history and ephemeral presence.
