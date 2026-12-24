# Project assistant context

The assistant composer offers the whole workspace or a project. The selected project ID is part of the durable request payload and idempotency fingerprint, so a recovered request keeps its original context. Existing clients that omit the field continue to use workspace retrieval.

For a project request, the API checks current workspace membership and project ownership before accepting the request, before a stream starts, and during generation. Keyword retrieval only considers active documents assigned to that project and indexed chunks from repositories directly associated with it. Vector retrieval uses the same repository predicate, plus its existing workspace, provider and model filters. A project without linked repositories has no source chunks. Neither strategy broadens to workspace results when a project has no matches.

Only recent conversation turns with the same project context enter the provider prompt. Older workspace turns have no project ID and remain available in the visible private conversation, but are not sent as history for a project request. New answers record their project ID. If a document is archived/moved, a source chunk disappears, or a repository is unlinked while the provider streams, the attempt stops before emitting another delta or saving an answer. The user can start a new request against the current scope.

The legacy synchronous `/intel/ask` endpoint applies the same project retrieval and history isolation when given `project_id`. Its provider call is synchronous, so it does not have the durable endpoint's midstream revalidation. Workspace context remains an explicit broader choice and is labeled in the composer.

Verification: synthetic API tests check two projects with matching documents, an unlinked then linked repository snapshot, a foreign-workspace project ID, history isolation across contexts, and a repository unlink during streaming. The full backend suite passed 133/133; Ruff and mypy with the repository CI flags passed. Frontend 11/11 and production build passed. Hosted PostgreSQL/pgvector and browser checks remain the integration gate. No external AI call was made.
