# Known issues and remaining acceptance

Latest remotely verified checkpoint f9ce5b5 (Actions48726689300); assistant checkpoint31a364d is also green. Prior browser recovery navigation failure is fixed. Current test counts/results are in DEVELOPMENT_PROGRESS.md; PostgreSQL/broker, frontend and mypy are verified within their recorded scope.

- The application is incomplete against SPEC.md. SPEC_AUDIT.md records all25 milestone groups; complete sentence-level QA/release acceptance remains unfinished.
- Live paid AI/embedding quality is unverified and prohibited during this execution. GitHub OAuth and real email delivery are absent; configured GitHub credentials have fixture-tested boundaries, not live-private verification.
- Private channel ACLs, channel read cursors and full notification event coverage remain incomplete. Async/incremental indexing, advanced analytics, exports and richer administration are absent.
- Durable assistant requests now support explicit input/partial erasure and conversation-linked cleanup. Automatic retention and post-revocation erasure policy remain incomplete. Per-delta SQL writes need load evaluation. Interrupted process recovery requires explicit stale retry after90 seconds. Legacy /intel/ask has no request-key contract.
- Local managed Grafana datasource queries received upstream403; remote monitoring checks pass. Preserve managed proxy/trust policy.
- Comprehensive accessibility/assistive technology, production load/penetration, encrypted off-host/PITR restore and deployment/rollback rehearsals remain incomplete. No production readiness or capacity guarantee is claimed.
- Full frontend dirty-form handling, richer code UX and unified synthetic demo seed remain incomplete. See audit for detailed source/evidence/gaps.

Current worker termination acceptance actually kills only a dedicated fixture process; the normal worker/scheduler stay running. Restore tests use separate disposable targets and preserve source volumes. These are useful bounded rehearsals, not proof of every operational failure mode.

Private channels use explicit grants, including administrators; creator and already-granted administrators manage access. Creator self-revocation is refused. If all authorized managers lose workspace membership, manager recovery/transfer is not yet provided. Privacy is immutable. Never bypass migration120's downgrade guard while private channels exist; an old application would treat them as public. Channel read cursors now exist; complete notification event coverage, large-channel count/query budgets and multi-device latency acceptance remain pending.
