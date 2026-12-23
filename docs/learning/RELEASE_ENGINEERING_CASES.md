# Release engineering case studies

Study role-based authorization, transactions, and application health endpoints first. The [identity chapter](03_IDENTITY_AND_SECURITY.md), [SQL chapter](02_API_AND_DATABASE.md), and [operations chapter](09_OPERATIONS.md) cover the prerequisites.

## Recovering management of a private channel

Read [collaboration handlers](../../backend/app/collab.py), [grant visibility](../../backend/app/channel_access.py), [membership changes](../../backend/app/auth.py), and [migration 180](../../backend/migrations/versions/180_private_channel_management.py).

An active private-channel grant carries the management designation. The grant's composite foreign key ties it to membership in the workspace. Workspace removal removes the grant. Downgrading the designated manager to viewer clears the designation. When an eligible explicitly granted member recovers management, the partial unique index and PostgreSQL channel-row lock preserve one designation. The operation leaves existing read grants in place. The event has a channel identifier, so current-grant filtering applies to audit reads.

```mermaid
sequenceDiagram
    participant Member
    participant API as recover_channel_manager
    participant DB as PostgreSQL
    Member->>API: Request recovery for private channel
    API->>DB: Lock channel and recheck membership and grant
    API->>DB: Check eligible managers
    alt No eligible manager
        API->>DB: Designate current grantee and save scoped event
        API-->>Member: 204
    else Manager exists
        API-->>Member: 409
    end
```

**Interview question** Why does the lock cover both the manager check and designation? Two requests could both observe an orphan before either writes. Serializing the decision lets one succeed and the next see an eligible manager. A unique constraint reinforces that rule in storage. A manual administrator override would be easier to operate when everyone leaves, but it would grant access to historical content outside the explicit membership policy. DevCollab leaves those channels sealed.

**Exercise** Trace both a role downgrade and a workspace removal through [private-channel tests](../../backend/tests/test_private_channels.py). Run the [PostgreSQL smoke](../../scripts/verify_private_channels.py) on isolated data and explain the two recovery status codes before inspecting the output.

## Associating an approved repository with a project

Read [repository reference handlers and models](../../backend/app/work_references.py) and the [project repository controls](../../frontend/src/WorkReferences.tsx). A direct association is a junction table keyed by project and repository. The API verifies project write access, archived state, and that the repository connection belongs to the same workspace. The React view combines direct associations with repositories derived from active issues. Removing a direct association changes only the junction row. Disconnecting the workspace repository removes dependent rows through foreign keys.

**Interview question** Why store direct associations separately from issue links? A project may need to show a repository before work has been linked to a commit. An issue still needs its own references after the project association is removed. A single list inferred entirely from issues conflates those two lifecycles.

**Exercise** Read the [repository API tests](../../backend/tests/test_work_references.py). Draw the project, repository, junction and issue-reference tables. Predict which rows remain after removing the direct association, archiving the project and disconnecting the repository. Check each prediction against the tests.

## Detecting failed migrations and resource exhaustion

Read the [API health endpoints](../../backend/app/main.py), [error handlers](../../backend/app/http_security.py) and [database rehearsal](../../scripts/verify_release_database.py). Readiness compares the applied Alembic revisions to the revisions bundled with the app and probes a core table. Liveness answers independently of the database. SQLAlchemy pool checkout expiration is reported as a temporary service failure.

**Interview question** Why separate readiness from liveness? When the database is unavailable, routing requests to the API fails. Restarting each API instance also adds connection churn. Liveness tells the supervisor the process is alive while readiness provides the routing decision. Requiring a matching migration revision detects a half-completed rollout, with the trade-off that an older process can lose readiness after the schema is upgraded.

**Exercise** Run the smoke in an isolated PostgreSQL development stack. Identify the synthetic schema conflict, explain how the script repairs it, and predict the API responses while the single connection is held. In a system-design interview, discuss how you would use an expand-and-contract migration strategy to support overlapping app versions.
