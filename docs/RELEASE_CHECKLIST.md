# Release checklist

The draft PR is the review surface. Record the exact commit and the Actions run when a gate passes. A run for an earlier commit is historical evidence. [Draft PR #1](https://github.com/sweetsantu05/ai-dev-collab-platform/pull/1)

| Gate | Current evidence and remaining work |
|---|---|
| Backend, frontend and integration CI | The theme correction passed all three jobs at `f3defe5`. Check the job results for the proposed release commit. |
| Browser and accessibility | The theme checkpoint passed 15 Chromium workflows in hosted CI. [Release acceptance](testing/RELEASE_ACCEPTANCE.md) records 25 sampled views in both themes, focused workflows and screenshots. Finish interaction-state, keyboard and assistive technology acceptance. |
| Functional requirements | Confirm each release requirement in the feature matrix. Core notification families, asynchronous indexing, analytics, scoped exports and audit diagnostics are implemented. Full notification push delivery, historical analytics, retention and other partial rows remain open. |
| Data integrity and isolation | Re-run the existing real-service concurrency, worker recovery, tenant and backup checks for the release commit. Verify any new schema migration and rollback against an isolated dataset. |
| Performance | Record current route and API measurements with workload, environment and dataset. Historical lab measurements cover a limited sample. |
| Deployment | Rehearse documented Linux, Windows and production-like startup. Verify TLS, persistent secrets, monitoring, backup and recovery with the intended infrastructure before any live release. |
| Portfolio demonstration | Rehearse the walkthrough using synthetic data. Seed the fixture twice on an isolated stack, then validate the learning materials and screenshots against the release candidate. |

## Unreleased changes

Theme changes now apply matched foreground and background colors to shared buttons. My Work shows workspace-scoped assignments with status filtering and direct links to issues. Review completion and failure notices link to existing reviews when the destination is still available to the recipient. Windows setup documents fast-forward updates, health checks, and Python and npm module entry points. The new checkpoints add work notifications, fenced indexing jobs, engineering analytics, scoped exports, manager audit and diagnostics, and an idempotent synthetic demo. See the feature matrix for the remaining requirements.

The exact release candidate and its acceptance evidence are still pending. See the [feature matrix](FEATURE_MATRIX.md), [specification audit](SPEC_AUDIT.md) and [latest checkpoint](RESUME_WORK.md).
