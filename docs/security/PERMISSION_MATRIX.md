# Permission matrix

The server is authoritative. An archived workspace is unavailable; an archived project is read-only. Membership is checked on each operation and current socket snapshot. See `tests/test_roles.py` and negative cases in work/collaboration/intel/tool tests.

| Operation | Owner | Admin | Developer | Viewer |
|---|---|---|---|---|
| Read active workspace/project, discussions, knowledge | Yes | Yes | Yes | Yes |
| Create/edit normal planning work and knowledge | Yes | Yes | Yes | No |
| Archive project / change project owner | Yes | Yes | Only if current project owner | No |
| Workspace rename / invitations | Yes | Yes | No | No |
| Change developer/viewer roles or remove them | Yes | Yes | No | No |
| Grant admin / edit admin membership | Yes | No | No | No |
| Transfer workspace ownership | Yes | No | No | No |
| Archive workspace | Yes | No | No | No |
| Connect configured credential-backed GitHub repository | Yes | Yes | No | No |
| Confirm issue tool preview | Yes, if preview author | Yes, if preview author | Yes, if preview author | No |
| Read private conversation / preview | Only its author | Only its author | Only its author | Only its author, where creation allowed |
| Own notification read/preferences / account sessions | Own only | Own only | Own only | Own only |

Message editing/deletion also uses author/administrative rules; possession of a channel ID never bypasses workspace ancestry. Owner membership is protected from ordinary removal/demotion; transfer uses a serialized workspace lock. Project ownership does not grant workspace administrator permissions. A preview is not a permission grant: confirmation checks the current role/project again.

Metrics use a separate server credential, not a workspace role. Webhook authentication uses a configured HMAC secret and delivery identity, not browser login. Tokens are never authorization shortcuts for arbitrary repositories or tenants.

QA members share developer-level planning permissions in the current policy; the five-role test matrix includes QA explicitly.
