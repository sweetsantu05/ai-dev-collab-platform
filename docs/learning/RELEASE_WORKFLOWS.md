# Working through the release features

## How a notification becomes a navigable record

```mermaid
sequenceDiagram
    participant Browser as React browser
    participant API as FastAPI
    participant DB as PostgreSQL
    Browser->>API: Change issue assignment with version
    API->>DB: Check workspace role and lock project
    API->>DB: Update issue and stage activity and eligible notices
    API->>DB: Commit the business change and notices together
    Browser->>API: Read workspace inbox
    API->>DB: Check current membership, private grants and live targets
    API-->>Browser: Scoped notices and available destinations
```

Read `backend/app/work.py`, `backend/app/collab.py` and `frontend/src/WorkspaceShell.tsx` together. Notice records are deduplicated by event and recipient. The shared inbox keeps private channels scoped to explicitly granted members, even for managers. Pending invitations are persisted separately, keyed to a verified email identity.

**Interview question:** Why check permissions again when showing a previously delivered notification? A saved notice reflects access when the event happened. Membership, private grants and resources can change before the notice is opened.

## How replacement indexing survives a stopped worker

```mermaid
sequenceDiagram
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Queue as RabbitMQ
    participant Worker as Celery worker
    participant Beat as Reconciler
    API->>DB: Commit idempotent queued job
    API->>Queue: Publish job ID
    Queue->>Worker: Deliver job
    Worker->>DB: Claim a numbered attempt with a lease
    Worker->>Worker: Fetch bounded, approved text at a pinned commit
    alt worker stops before publication
        Beat->>DB: Requeue the expired attempt
        Beat->>Queue: Deliver the same durable job again
    else active claim and current access
        Worker->>DB: Replace chunks and publish metadata atomically
    end
```

See `backend/app/repository_jobs.py`, `backend/app/github_routes.py`, and `scripts/verify_index_worker_recovery.py`. The job row outlives the queue message. The version and lease fence protect publication, and the previous valid index stays searchable until a new one commits.

**Interview question:** Why is broker acknowledgement insufficient? It confirms a message operation. The durable job state and attempt check determine whether a worker may commit an index.

## How the reports avoid misleading numbers

Review [engineering analytics](../ENGINEERING_ANALYTICS.md), then trace the React date filters through `backend/app/analytics.py` and its fixture tests. Current issue status is a snapshot. Daily completions describe the last recorded completion of currently completed issues. Lead time measures creation to completion. Historical cycle time and time-to-resolution metrics require further event history.

**Interview question:** What prevents another tenant's data from reaching an export? The server checks manager role for the selected workspace and applies the same workspace scope in each report query. It independently validates any project filter. CSV serialization also neutralizes spreadsheet formula prefixes.

## Presenting this work

- **Recruiter introduction:** DevCollab AI is a developer collaboration workspace for project delivery, communication and code intelligence. I can show its working demo and explain the decisions behind it.
- **Two-minute technical explanation:** Start with a versioned issue change, then trace its persistent notification and current permission check. Switch to a repository indexing job and explain how the queue and database recover a killed worker. Finish with a scoped export and one real integration test.
- **System design discussion:** Compare this modular monolith with splitting delivery and intelligence into services. Discuss how splitting would change transaction boundaries, authorization, broker contracts and observability. Point to the product's current limits and test evidence.
- **AI-assisted engineering:** Describe where AI helped with implementation and testing. Walk through a specific change you reviewed, its regression test and any trade-off you accepted. Keep claims aligned with the repository evidence.
