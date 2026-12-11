# API reference

This route inventory is generated from the current FastAPI OpenAPI schema. Native development serves interactive `/docs` and `/openapi.json`; development Nginx proxies `/api/` only. Use the native API or export schema locally rather than assuming `/docs` is exposed by the static frontend.

Protected routes accept a short-lived bearer token and validate a live SQL session. Cookie refresh/logout require X-Requested-With: DevCollab; production also requires the exact configured Origin. Workspace paths are server-authorized, and private conversations/previews additionally require ownership. Do not put credentials in URLs.

| Method | Path | Summary |
|---|---|---|
|POST|`/api/v1/auth/register`|Register |
|POST|`/api/v1/auth/login`|Login |
|POST|`/api/v1/auth/refresh`|Refresh |
|POST|`/api/v1/auth/logout`|Logout |
|GET|`/api/v1/auth/me`|Me |
|PATCH|`/api/v1/auth/me`|Edit Me |
|POST|`/api/v1/auth/password/change`|Change Password |
|POST|`/api/v1/auth/password/forgot`|Forgot |
|POST|`/api/v1/auth/password/reset`|Reset Password |
|POST|`/api/v1/auth/verify`|Verify |
|GET|`/api/v1/auth/sessions`|Sessions |
|DELETE|`/api/v1/auth/sessions/{session_id}`|Revoke |
|GET|`/api/v1/workspaces`|List Spaces |
|POST|`/api/v1/workspaces`|Create Space |
|PATCH|`/api/v1/workspaces/{workspace_id}`|Edit Space |
|DELETE|`/api/v1/workspaces/{workspace_id}`|Archive Space |
|GET|`/api/v1/workspaces/{workspace_id}/members`|Members |
|POST|`/api/v1/workspaces/{workspace_id}/invitations`|Invite |
|DELETE|`/api/v1/workspaces/{workspace_id}/invitations/{invite_id}`|Cancel Invite |
|GET|`/api/v1/invitations`|Invitations |
|POST|`/api/v1/invitations/{invite_id}/accept`|Accept |
|PATCH|`/api/v1/workspaces/{workspace_id}/members/{target_id}`|Assign Role |
|DELETE|`/api/v1/workspaces/{workspace_id}/members/{target_id}`|Remove Member |
|POST|`/api/v1/workspaces/{workspace_id}/ownership/{target_id}`|Transfer Owner |
|POST|`/api/v1/workspaces/{workspace_id}/assistant/requests`|Submit |
|GET|`/api/v1/workspaces/{workspace_id}/assistant/requests`|Request History |
|GET|`/api/v1/workspaces/{workspace_id}/assistant/requests/{request_id}`|Detail |
|DELETE|`/api/v1/workspaces/{workspace_id}/assistant/requests/{request_id}`|Erase Request |
|POST|`/api/v1/workspaces/{workspace_id}/assistant/requests/{request_id}/cancel`|Cancel |
|POST|`/api/v1/workspaces/{workspace_id}/assistant/requests/{request_id}/retry`|Retry |
|POST|`/api/v1/workspaces/{workspace_id}/assistant/requests/{request_id}/stream`|Stream |
|GET|`/api/v1/workspaces/{workspace_id}/projects`|List Projects |
|POST|`/api/v1/workspaces/{workspace_id}/projects`|Create Project |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}`|Get Project |
|PATCH|`/api/v1/workspaces/{workspace_id}/projects/{project_id}`|Edit Project |
|POST|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues`|Create Issue |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues`|List Issues |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}`|Get Issue |
|PATCH|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}`|Edit Issue |
|POST|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}/move`|Move Issue |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}/comments`|Comments |
|POST|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}/comments`|Add Comment |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}/dependencies`|Dependencies |
|POST|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}/dependencies`|Add Dependency |
|DELETE|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/issues/{issue_id}/dependencies/{depends_on_id}`|Unlink |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/sprints`|Sprints |
|POST|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/sprints`|Add Sprint |
|PATCH|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/sprints/{sprint_id}`|Transition Sprint |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/sprints/{sprint_id}/progress`|Sprint Progress |
|GET|`/api/v1/workspaces/{workspace_id}/projects/{project_id}/activity`|Project Activity |
|GET|`/api/v1/workspaces/{workspace_id}/dashboard`|Dashboard |
|GET|`/api/v1/workspaces/{workspace_id}/channels`|Channels |
|POST|`/api/v1/workspaces/{workspace_id}/channels`|Create Channel |
|GET|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/messages`|History |
|POST|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/messages`|Send |
|PATCH|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/messages/{message_id}`|Edit |
|DELETE|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/messages/{message_id}`|Remove |
|GET|`/api/v1/workspaces/{workspace_id}/activity`|Activity |
|GET|`/api/v1/workspaces/{workspace_id}/notifications`|Notices |
|POST|`/api/v1/workspaces/{workspace_id}/notifications/read`|Mark Seen |
|PUT|`/api/v1/workspaces/{workspace_id}/notifications/preferences`|Preferences |
|GET|`/api/v1/workspaces/{workspace_id}/search`|Search |
|GET|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/members`|Channel Members |
|PUT|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/members/{member_id}`|Grant Channel |
|DELETE|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/members/{member_id}`|Revoke Channel |
|POST|`/api/v1/workspaces/{workspace_id}/channels/{channel_id}/read`|Read Messages |
|GET|`/api/v1/workspaces/{workspace_id}/github`|Connections |
|POST|`/api/v1/workspaces/{workspace_id}/github`|Connect |
|POST|`/api/v1/workspaces/{workspace_id}/github/{cid}/sync`|Sync |
|GET|`/api/v1/workspaces/{workspace_id}/github/{cid}/pulls/{number}`|Pull |
|POST|`/api/v1/workspaces/{workspace_id}/github/{cid}/index`|Index Repository |
|GET|`/api/v1/workspaces/{workspace_id}/github/integration-status`|Integration Status |
|POST|`/api/v1/workspaces/{workspace_id}/github/webhooks/{cid}`|Webhook |
|GET|`/api/v1/workspaces/{workspace_id}/github/embedding-capabilities`|Embedding Capabilities |
|POST|`/api/v1/workspaces/{workspace_id}/github/{cid}/embeddings`|Embed Sources |
|POST|`/api/v1/workspaces/{workspace_id}/github/vector-search`|Search Vectors |
|DELETE|`/api/v1/workspaces/{workspace_id}/github/{cid}`|Disconnect |
|GET|`/api/v1/workspaces/{workspace_id}/github/{cid}`|Repository Detail |
|GET|`/api/v1/workspaces/{workspace_id}/intel/capabilities`|Capabilities |
|GET|`/api/v1/workspaces/{workspace_id}/intel/reviews`|Reviews |
|POST|`/api/v1/workspaces/{workspace_id}/intel/reviews`|Submit |
|POST|`/api/v1/workspaces/{workspace_id}/intel/reviews/{review_id}/retry`|Retry Review |
|GET|`/api/v1/workspaces/{workspace_id}/intel/reviews/{review_id}`|Review Detail |
|POST|`/api/v1/workspaces/{workspace_id}/intel/reviews/{review_id}/cancel`|Cancel Review |
|PATCH|`/api/v1/workspaces/{workspace_id}/intel/reviews/{review_id}/findings/{index}`|Mark Finding |
|GET|`/api/v1/workspaces/{workspace_id}/intel/knowledge`|Knowledge |
|POST|`/api/v1/workspaces/{workspace_id}/intel/knowledge`|New Doc |
|GET|`/api/v1/workspaces/{workspace_id}/intel/knowledge/{doc_id}`|Document Detail |
|PUT|`/api/v1/workspaces/{workspace_id}/intel/knowledge/{doc_id}`|Edit Doc |
|GET|`/api/v1/workspaces/{workspace_id}/intel/knowledge/{doc_id}/history`|Document History |
|GET|`/api/v1/workspaces/{workspace_id}/intel/knowledge/{doc_id}/history/{version}`|Document Revision |
|GET|`/api/v1/workspaces/{workspace_id}/intel/search`|Search |
|GET|`/api/v1/workspaces/{workspace_id}/intel/conversations`|Conversations |
|GET|`/api/v1/workspaces/{workspace_id}/intel/conversations/{thread_id}`|Conversation |
|DELETE|`/api/v1/workspaces/{workspace_id}/intel/conversations/{thread_id}`|Delete Conversation |
|POST|`/api/v1/workspaces/{workspace_id}/intel/ask`|Ask |
|GET|`/api/v1/workspaces/{workspace_id}/intel/tools`|Registry |
|POST|`/api/v1/workspaces/{workspace_id}/intel/tools/invoke`|Invoke |
|POST|`/api/v1/workspaces/{workspace_id}/intel/tools/previews/{preview_id}/confirm`|Confirm |
|GET|`/health/live`|Live |
|GET|`/health/ready`|Ready |

## Knowledge revision endpoints

GET `/api/v1/workspaces/{workspace_id}/intel/knowledge/{doc_id}/history?offset=0` lists at most30 revision metadata records, newest first. GET the same path with `/{version}` for one read-only snapshot. Both recheck active workspace membership and document ancestry, including archived document history. Knowledge create/edit accepts nullable project_id; a linked project must belong to the same workspace and permit writes. The update version and revision snapshot publish atomically.

## Request and failure contracts

Use the OpenAPI request/response models for exact fields and bounds. Updates to issues, reviews and documents use versions; reload/review a 409 rather than automatically overwriting. Issue moves accept version/status and at most one before_id/after_id; absent anchors append to the stored lane. List limits/offsets are bounded; filters apply before paging. Client-generated message nonces and tool preview identities handle retry boundaries.

401: missing/expired/revoked identity; 403: denied role/CSRF/metrics; 404: missing or inaccessible scoped resource; 409: stale write/current-state conflict; 413: body exceeds 2 MiB; 422: invalid input; 429: rate limit; 503: dependency/configuration unavailable. Validation omits submitted input. Responses carry X-Request-ID and API Cache-Control no-store.

The channel WebSocket route is registered in `collab_socket.py` and is not in OpenAPI. It accepts bearer authorization in its first bounded JSON frame, then only heartbeat/typing controls. It does not accept a URL token or replace REST message persistence.

External AI/embeddings require explicit consent and configured capability. Fixture GitHub data and demo vectors/providers are labeled; successful fixture responses do not establish live service verification.

## Durable assistant streaming

POST `/api/v1/workspaces/{workspace}/assistant/requests` accepts question, UUID submission_key, optional conversation_id, retrieval_mode and allow_external. Same user/workspace/key plus identical input returns the existing request; changed input returns409. GET `/{id}` returns status/attempt/partial/error/conversation_id. POST `/{id}/stream`, `/{id}/cancel`, `/{id}/retry` accept `{attempt: integer}`. Stream returns NDJSON start/delta/done/stopped/error frames. Retry is explicit for stopped or stale attempts; it can start another provider call. All operations require current membership and request ownership. See ASSISTANT_STREAMING.md for state/retention limits.

DELETE an owned durable assistant request to remove its input/partial output and invalidate generation. Its scoped key/fingerprint/state metadata remains as a tombstone; stream/retry return410 for removed content. Completed conversation messages remain until the conversation itself is deleted; conversation deletion erases its related request content as well.

GET the request collection with bounded offset pagination for private metadata. Detail includes the owned original question and retrieval mode. Stream/retry bodies accept allow_external: true only as a fresh operation grant; external processing also requires the original immutable payload grant. Altered original consent requires a new request/key. Missing renewed consent returns422 before provider/embedding calls. Provider SSE has60-second total/20-second network limits.

Private channels: POST channels accepts `private` (default false); privacy is immutable. GET channels returns only accessible channels with `private` and `can_manage`. GET channel members lists grants; PUT/DELETE member UUID grants/revokes idempotently for the creator or an explicitly granted administrator. Unassigned administrators cannot read private channels. The creator retains access. All content paths return404 when channel access is absent; viewers can read but cannot send or manage grants. Current access also filters search, activity, notifications and sockets.

POST `/workspaces/{workspace_id}/channels/{channel_id}/read` accepts `{message_id}` (nonnegative; zero is a monotonic no-op). Nonzero IDs must identify an existing message in the accessible channel. Returns the retained maximum watermark; delayed/simultaneous calls cannot reduce it. Viewers may acknowledge reads. GET channels now includes the current user's unread count, excluding their own messages. Deleted/foreign message IDs return404, malformed IDs422, inaccessible channels404 and concurrent read-state removal409.
