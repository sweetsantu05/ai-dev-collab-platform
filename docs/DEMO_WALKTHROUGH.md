# Demonstrate the actual application

Use an isolated local development/test stack, not production data. Register a fresh synthetic account; there is no published shared-password demo account. Keep AI_PROVIDER=demo and use the explicit demo embedding overlay only when PostgreSQL vector demonstration is desired. Capture screenshots only from the real running UI.

## Seed the synthetic workspace

For native development, run `python scripts/dev.py --mode native --seed-demo` or `.\scripts\start.ps1 -Mode Native -SeedDemo` in PowerShell. The flag is explicit and requires development mode and deterministic demo AI. It creates an ignored local mail capture and an ignored private `.devcollab/demo-credentials.json` with a random password only if no demo password is already supplied. Read that file privately to sign in as the two labeled synthetic accounts; do not share or commit it. Repeating the command with the same native database and credentials resumes the same fixture. The native seed contacts only the loopback API and fixture repository.

### Five-minute interview walkthrough

| Time | Demonstration |
|---|---|
| 0:00–0:45 | Sign in as the synthetic lead and open Compass Engineering. Explain the real persisted dashboard and the SQLite native profile. |
| 0:45–1:45 | Open CMP. Filter its four issues, move one board card, and show the active sprint. |
| 1:45–2:45 | Open the synthetic repository and its indexed fixture. Follow a source citation, then show the rollout knowledge document. |
| 2:45–3:45 | Show deterministic demo AI review and one finding. Explain that keyword retrieval is available without pgvector in native mode. |
| 3:45–4:30 | Switch to the synthetic teammate account, inspect the release channel mention and notification. |
| 4:30–5:00 | Show Analytics, `python scripts/dev.py --action status`, and the latest verified CI result. State which external integrations remain opt-in. |

The existing Compose demonstration below remains useful when PostgreSQL, pgvector and the worker are part of the presentation.

Run on an isolated Compose development project with the test-mail overlay and `AI_PROVIDER=demo`. Choose a development-only password of at least 12 characters and load it into `DEVCOLLAB_DEMO_PASSWORD` in your shell. Then run from the checkout root:

```bash
docker compose -f compose.yaml -f infrastructure/test-mail.yaml up -d --wait
docker compose -f compose.yaml -f infrastructure/test-mail.yaml exec -T -e DEVCOLLAB_DEMO_PASSWORD backend python - < scripts/seed_demo.py
unset DEVCOLLAB_DEMO_PASSWORD
```

Sign in as `demo-portfolio-lead@example.org` or `demo-portfolio-dev@example.org` with the password you chose. Open **Compass Engineering (synthetic portfolio)**. You can set `DEVCOLLAB_DEMO_NAMESPACE` to a new lowercase name and pass it through Compose with `exec -e DEVCOLLAB_DEMO_NAMESPACE` for a separate fixture. The script requires loopback, development/test settings and local synthetic mail capture. It uses normal registrations, invitation verification, API permissions, review and indexing jobs. With the same namespace and credentials it reuses the account and fixture resources without replacing their content. Rerunning after an incomplete run continues the workflow.

In PowerShell, use `Get-Content scripts/seed_demo.py -Raw | docker compose -f compose.yaml -f infrastructure/test-mail.yaml exec -T -e DEVCOLLAB_DEMO_PASSWORD backend python -`. Keep the seed password private and remove it from the shell environment when finished.

## Present the application

1. Open Overview in the seeded workspace. The delivery counts come from four synthetic issues and the two seeded sprints. A newly created workspace starts empty.
2. Create project DEMO, then two issues. Assign yourself, add a comment, change priority and move a card using the status control. Reorder using arrows or pointer drop, reload and show persistence.
3. Filter by priority/type/label; explain page-local counts and server-side pagination. Create/start a dated sprint, assign an issue and show actual completion progress.
4. Open Repositories, connect the labeled synthetic fixture, choose its branch and index. Search an actual fixture symbol; inspect commit/path/line citations. Open its sample pull request and request a clearly labeled demo analysis. Inspect cited paths, draft test ideas and findings, then explain why a human still reviews the complete diff. Do not present this as access to a real private repository or a paid model.
5. Open AI studio and submit Python containing a bare `except:`. Wait for the durable demo review, inspect the narrow rule finding, resolve and reopen it. Explain why this is deterministic demo behavior rather than a general model.
6. Add a knowledge document about your synthetic release. Ask a matching question, inspect quoted sources and reload conversation history. If demo vectors are enabled, demonstrate explicitly labeled test-vector retrieval; do not claim semantic accuracy.
7. Open controlled issue drafting, preview a new issue, show no issue was created, then explicitly confirm. Follow the created issue link. Explain private expiry/current authorization/atomic confirmation.
8. With a second verified synthetic account/invitation and private test mail capture, send a mention. Show the second browser's message, unread notice, read state and reload persistence. Do not expose tokens in the presentation.
9. Use Ctrl/Cmd+K to search and navigate. Switch themes and demonstrate Escape/focus. Open Analytics to contrast current workload with completions during a selected UTC period, then export a scoped report as the demo owner.
10. Finish with SYSTEM_ARCHITECTURE.md, one PostgreSQL race test, the current CI outcome and a feature-matrix gap. Honest limitations are part of the engineering demonstration.

## Eight-minute portfolio walkthrough

| Time | What to show |
|---|---|
| 0:00–0:50 | Sign in with the seeded lead, open the synthetic workspace and explain the dashboard. Show guided setup with a separate empty workspace if time permits. |
| 0:50–2:10 | Open CMP and create a subtask from an issue. Move it on the board, assign yourself, and show its sprint and My Work entry. |
| 2:10–3:25 | Open the synthetic repository and its completed indexing job. Associate it with CMP and attach its sample pull request to an issue. Explain what a repository reference stores. |
| 3:25–4:55 | Open a project knowledge document and ask a matching question in the demo assistant. Show a stored citation and resolve a finding from the seeded review. |
| 4:55–6:15 | Switch to the seeded teammate in a separate browser session. Send a mention, mark it read, then show the private channel grant controls and explain manager recovery. |
| 6:15–7:30 | Filter Analytics to the project and export CSV and JSON as the owner. Open the administration audit and diagnostics views and identify an event generated during the walkthrough. |
| 7:30–8:00 | Show the architecture diagram, the current Actions run and the external integrations that require independent verification. |

Rehearse only against disposable synthetic data. In the release rehearsal, running the seed twice on the same migrated SQLite database preserved one workspace, two members, one project, four issues, two sprints, one repository, one document, one review and one message.

Current synthetic captures include the [desktop workspace](assets/liquid/demo/desktop.png), [mobile analytics](assets/liquid/demo/mobile.png), and [project repository panel](assets/liquid/projects/repository-association-light-390.png).
