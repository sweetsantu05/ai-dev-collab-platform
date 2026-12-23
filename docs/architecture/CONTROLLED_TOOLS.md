# Controlled tools and confirmation

app/tools.py exposes an explicit discriminated union of permitted calls. Pydantic rejects unknown names and extra arguments. One request invokes one bounded handler, with no recursive agent loop. Read handlers use workspace-scoped domain lookups and retrieval. Every invocation adds a safe activity summary without copying source code into logs.

Drafting validates the project and issue fields, then stores an expiring ToolPreview tied to the requester. No issue exists at this stage. A separate Confirmation with confirmed=true rechecks membership, project state, preview owner and expiry. The row lock and version claim serialize concurrent confirmations. work.persist_issue stages domain state and activity without committing. The confirmation assigns issue_id and commits everything together. Replayed confirmations return that same accessible issue.

```mermaid
sequenceDiagram
  participant User
  participant ToolAPI
  participant SQL
  User->>ToolAPI: draft_issue(validated fields)
  ToolAPI->>SQL: store expiring user-bound preview
  ToolAPI-->>User: preview, no issue created
  User->>ToolAPI: confirmed=true
  ToolAPI->>SQL: lock/claim preview and recheck access
  ToolAPI->>SQL: stage issue, activity and preview result
  ToolAPI->>SQL: commit
  ToolAPI-->>User: created issue identifier
```

tests/test_tools.py checks preview privacy, expiry, unknown tool rejection and replay idempotency. scripts/verify_tools.py runs simultaneous confirmations against real PostgreSQL and checks one issue and one audit event. frontend/e2e/tools.spec.ts proves preview has no write before the user confirms.

Interview question: why not call the original committing endpoint from confirmation? An early commit could create an issue and crash before recording the preview result, duplicating issues on retry. Shared transaction-owned domain persistence avoids that partial commit. Exercise: force a failure between staging the issue and final commit and verify both records roll back.

These are controlled application tools. The provider currently does not autonomously select tools. Adding a model planner would require a separate bounded orchestration layer while retaining these authorization and confirmation boundaries.
