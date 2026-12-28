# Threat model

Assets are account sessions, private source, workspace planning data, conversations, integration credentials and service availability. Trust boundaries are browser→API, API→database/cache/broker, worker→provider, repository→index, and webhook sender→API.

| Threat | Control in source | Residual risk / verification |
|---|---|---|
| Cross-tenant object reference | `auth.require_member`, `work.project_access`, `intel.scoped`, `intel.thread_for` | Shared database role; enforce predicates on every new query; tenant-negative tests |
| Stolen/replayed refresh token | Hashes, row lock, one-use update, live session revocation in `auth.refresh` | Browser/device compromise remains possible; monitor replay without recording tokens |
| Prompt injection in indexed code | Source treated as data; schema validation; tools separated from model generation | Model prose may still be incorrect; citations require human review |
| Arbitrary code or SSRF | No submitted-code execution; fixed provider/GitHub hosts; eligible-path and repository allowlists | Provider and repository access are still network dependencies |
| Duplicate delivery / stale worker | SQL version claim and finalization fence in `intel`; unique message nonce; atomic tool confirmation | Not a global exactly-once delivery guarantee |
| Oversized bodies / provider output | API/proxy byte limits, bounded index/input/output, throttles | Load limits need production sizing; slow-client protection belongs at edge |
| Secrets in logs/exports | Route-template logs, parameter hiding, safe errors, private `.env`, redacted secret scan | Operator logs/dumps/backups require separate access control and retention |
| Malicious Markdown | `SafeMarkdown.tsx` disables raw HTML/images and sanitizes URLs; CSP | Reassess dependencies and custom renderers when adding features |
| WebSocket privilege retained after removal | Every snapshot checks current session, membership and channel | Polling means revocation is observed on the next bounded check |
| Forged/replayed GitHub event | Raw-byte HMAC, UUID and payload digest uniqueness | Secret rotation and provider delivery retries require operator procedures |
| Mail token disclosure or insecure SMTP | Challenge digest in SQL, encrypted outbox payload, TLS certificate validation, no token in mail URLs and generic worker errors | SMTP is at least once; a crash after provider acceptance can duplicate mail, and live provider delivery is unverified |
| PR diff prompt injection or invented findings | Server-owned connected-repository scope, bounded patch excerpts, explicit external consent, likely-secret screening, source-number validation and exact changed-line review evidence | Citation numbers do not prove semantic support; humans review complete diffs and provider quality |
| Cross-tenant notice signal | Socket first-frame bearer, live session and membership checks, recipient/workspace/private-channel SQL filters; no notice body in frames | Each connected browser polls SQL every five seconds; representative population load remains unmeasured |

Use synthetic tenants for attack tests. Never probe an unrelated account or repository. Threat-model additions should accompany new providers, exports, attachments, webhooks or administrative capabilities.
