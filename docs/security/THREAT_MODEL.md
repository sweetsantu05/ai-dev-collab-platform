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

Use synthetic tenants for attack tests. Never probe an unrelated account or repository. Threat-model additions should accompany new providers, exports, attachments, webhooks or administrative capabilities.
