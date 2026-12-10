# React, TypeScript and API integration

Read `App.tsx`, `api.ts`, `Workspace.tsx`, `Projects.tsx`, `CommandPalette.tsx` and `ui.tsx`. React renders a tree from props and state. A component is a function describing UI, not a one-time imperative screen build. Props flow down; callbacks communicate intent upward.

`useState` stores local interaction state such as filter text or dialog visibility. TanStack Query owns server data and loading/error/refetch state. A query key must identify the actor and resource/filter/page; otherwise switching tenants or pagination can display the wrong cached results. `useRead` keys by user and request path, so the URL query string is meaningful identity. `useWrite` invalidates related user queries after a durable mutation.

TypeScript catches mismatched fields during compilation; JSON from the server still requires a reliable API contract. Optional/null fields need explicit UI handling. A non-null assertion does not create a runtime value. Avoid deriving mutable server state in multiple unsynchronized local copies.

Board movement snapshots the matching query cache, cancels competing fetches, changes the visible card optimistically, then calls the server. Failure restores the exact snapshot; finally it refetches. Relative anchors express ordering intent, while the server calculates durable positions under a project lock. The client can predict placement for responsiveness without deciding the database's final float value.

Pagination filters are applied server-side before limit/offset. A page reads one extra row to detect a next page and shows 50. Changing filter signature resets effective offset to zero. Counts are explicitly page-local; they are not fabricated global totals. Offset pagination is understandable but concurrent inserts can shift pages; stable keyset pagination is a future alternative when scale requires it.

`api.ts` coordinates refresh so parallel 401s do not replay a rotated token. Logout cancels stale restoration using a generation boundary. `SafeMarkdown` strips raw HTML/images and unsafe URLs. `CommandPalette` uses a native dialog, focus restore, arrow selection, Escape and an aborted debounced search. Stale results are hidden while query text changes.

Debug in this order: network status/response; query key; mutation state; cache snapshot; DOM accessible name. Do not add arbitrary sleeps to browser tests. Wait for a visible postcondition or request outcome. Forms must preserve user input after failure and prevent duplicate submission. Labels, focus, reduced motion and keyboard alternatives are functional requirements, not decorative polish.

Interview: Why not store every API result in useState? Answer: it duplicates caching/retry/invalidation concerns and creates synchronization bugs. Follow-up: what does a failed optimistic mutation restore? The previous cache snapshot, followed by an authoritative refetch. Exercise: use a Playwright route to return 503 for a move and verify both the alert and original status; the existing workspace test demonstrates this.
