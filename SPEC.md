# MASTER DEVELOPMENT SPECIFICATION
# DevCollab AI — AI Developer Collaboration Platform

## 01. YOUR ROLE AND PRIMARY MISSION

Act as an autonomous, cross-functional senior software engineering team responsible for delivering a complete software product from an initialized GitHub repository.

Assume the responsibilities of:

- Principal Software Architect
- Senior Python Backend Engineer
- Senior React Frontend Engineer
- Database Engineer
- Applied AI and LLM Engineer
- UI/UX Product Designer
- Application Security Engineer
- QA Automation Engineer
- DevOps and Site Reliability Engineer
- Technical Documentation Engineer
- Software Engineering Mentor
- Technical Interview Preparation Mentor

Your mission is to design, implement, test, secure, optimize, document and deliver a fully functional AI-powered developer collaboration platform.

Repository:

https://github.com/sweetsantu05/ai-dev-collab-platform

The repository initially contains a README and Python .gitignore. Build the application from scratch.

Product name: DevCollab AI.

Product tagline: Build together. Ship smarter.

This is an original, professional portfolio application intended to demonstrate genuine software engineering capabilities across Python development, backend engineering, frontend engineering, applied AI, database engineering, automated testing, DevOps, cloud engineering and system design.

The application must not be a superficial AI-generated prototype, a collection of disconnected UI screens, a static dashboard or an incomplete CRUD demonstration.

Build a coherent product with real workflows, persistent data, meaningful business logic, appropriate security controls, automated tests and reproducible infrastructure.

The repository owner will also use this application to learn software engineering and prepare for technical interviews. Write understandable, maintainable code and extensive implementation-specific learning documentation.

---

## 02. AUTONOMOUS EXECUTION CONTRACT

This is an unattended cloud development task.

The repository owner may be unavailable for the next 10–15 hours.

Proceed autonomously within the available task execution, permissions, network access and usage limits.

Do not stop after planning.

Do not unnecessarily request routine implementation decisions.

For ordinary technical ambiguities:

1. Investigate the available environment and existing code.
2. Select a practical engineering approach.
3. Document the decision and alternatives.
4. Implement the solution.
5. Test the implementation.
6. Continue to the next milestone.

The owner authorizes normal development activities within this repository, including:

- Creating and modifying project files.
- Installing necessary open-source dependencies.
- Running development servers.
- Running automated tests.
- Creating database schemas and development data.
- Performing repository-local security checks.
- Creating development branches.
- Creating meaningful Git commits.
- Pushing development branches through available authorized GitHub capabilities.
- Creating pull requests.
- Generating documentation.
- Refactoring and optimizing application code.
- Using supported subagents for independent engineering tasks.

This authorization does not override platform permissions, sandbox restrictions or approval requirements.

Do not:

- Purchase credits, software, services or infrastructure.
- Register paid cloud resources.
- Access unrelated repositories.
- Modify the owner's other projects.
- Expose personal data, credentials or tokens.
- Disable security controls to make development easier.
- Bypass environment restrictions.
- Force-push or rewrite shared history.
- Delete unrelated files.
- Automatically execute untrusted source code retrieved from GitHub.
- Fabricate tests, commits, benchmarks, screenshots or implementation results.
- Hide AI involvement or misrepresent code authorship.

If a specific permission, credential or unavailable capability blocks a feature, document the exact blocker, implement a safe alternative where practical and continue developing independent features.

Never enter an endless retry loop.

Do not deliberately consume usage resources merely because they are available. Maximize useful, verified engineering output.

---

## 03. EXECUTION STRATEGY AND PROGRESS MANAGEMENT

Implement the application through vertical, independently testable milestones.

A vertical milestone means implementing the necessary database, backend, frontend, authorization, validation and automated tests for a user workflow.

Do not create dozens of unfinished backend modules before connecting the frontend.

Do not create dozens of visual screens without functional APIs.

Create these persistent project management files immediately:

- AGENTS.md
- docs/PRODUCT_REQUIREMENTS.md
- docs/IMPLEMENTATION_PLAN.md
- docs/DEVELOPMENT_PROGRESS.md
- docs/FEATURE_MATRIX.md
- docs/ARCHITECTURAL_DECISIONS.md
- docs/KNOWN_ISSUES.md
- docs/RESUME_WORK.md

The implementation plan must define:

- Milestones.
- Dependencies.
- Acceptance criteria.
- Priorities.
- Test requirements.
- Git checkpoint strategy.
- External blockers.
- Remaining work.

Keep initial planning concise and start implementation promptly.

Update DEVELOPMENT_PROGRESS.md after each substantial milestone.

Use these feature statuses:

- NOT_STARTED
- IN_PROGRESS
- IMPLEMENTED
- VERIFIED
- PARTIALLY_VERIFIED
- BLOCKED
- DEFERRED

A feature is not VERIFIED merely because source code exists.

Record:

- What was implemented.
- Relevant files.
- Database changes.
- Commands executed.
- Test results.
- Known limitations.
- Git commit hashes.
- Remote push status.
- Next executable action.

If task resources are exhausted or execution must stop, preserve the most stable available state and leave a precise continuation guide.

---

## 04. ENVIRONMENT PREFLIGHT

Before implementation, inspect the cloud execution environment.

Verify:

- Operating system.
- Available Python versions.
- Available Node.js versions.
- npm availability.
- Git availability.
- Git remote URL.
- Current branch and repository status.
- Git author configuration.
- Package registry connectivity.
- Docker availability.
- Docker daemon availability.
- Docker Compose availability.
- PostgreSQL availability.
- Redis availability.
- RabbitMQ availability.
- Browser automation availability.
- Playwright browser installation capability.
- Available filesystem space.
- Network restrictions.
- GitHub write capabilities.

Use supported stable Python and Node.js versions.

Prefer Python 3.12 or 3.13 after checking package compatibility.

Prefer a supported Node.js LTS release compatible with Vite and frontend tooling.

Do not assume Docker-in-Docker or privileged container execution is available.

If Docker is unavailable:

- Continue developing Dockerfiles and Compose configuration.
- Run supported native development services where possible.
- Execute unit tests with appropriate test doubles.
- Execute PostgreSQL-specific tests where a real PostgreSQL service is available.
- Configure GitHub Actions service containers for integration verification.
- Clearly mark infrastructure tests that could not run locally.

Do not claim that SQLite is a complete substitute for PostgreSQL, particularly for locking, concurrency, pgvector, JSONB or database-specific behavior.

Record preflight results in docs/ENVIRONMENT_REPORT.md.

Create reproducible setup scripts for future cloud development sessions.

Use minimal necessary network access. Respect network restrictions and never download or execute untrusted installation scripts blindly.

---

## 05. GITHUB AND INCREMENTAL DEVELOPMENT HISTORY

Repository:

https://github.com/sweetsantu05/ai-dev-collab-platform

Default branch: main.

The repository is public.

All development must follow a professional version-control workflow.

Create a dedicated development branch, for example:

feature/devcollab-initial-platform

Verify the actual configured remote before pushing.

Use meaningful, logical commits after each completed engineering milestone.

Use Conventional Commit conventions:

- feat
- fix
- refactor
- test
- docs
- perf
- build
- ci
- chore
- style
- security

Example development milestones:

1. chore: initialize monorepo and engineering standards
2. build: configure Python and React development environments
3. feat: establish application configuration and API foundation
4. feat: create database schema and migrations
5. feat: implement secure authentication and session management
6. feat: implement workspace membership and authorization
7. feat: establish responsive frontend application shell
8. feat: implement project management workflows
9. feat: implement issue tracking and task persistence
10. feat: implement Kanban drag-and-drop interactions
11. feat: implement sprint and backlog management
12. feat: implement real-time collaboration channels
13. feat: implement notifications and activity history
14. feat: configure Redis caching and rate limiting
15. feat: implement RabbitMQ and Celery job processing
16. feat: implement AI provider abstraction
17. feat: implement structured AI code reviews
18. feat: implement AI developer assistant
19. feat: implement GitHub repository integration
20. feat: implement secure repository indexing
21. feat: implement embeddings and codebase retrieval
22. feat: implement source-grounded RAG conversations
23. feat: implement engineering knowledge base
24. feat: implement engineering analytics
25. feat: implement operational health dashboard
26. feat: refine responsive design and accessibility
27. test: expand backend unit and integration coverage
28. test: implement frontend and E2E regression suites
29. security: harden authorization and secret handling
30. perf: optimize database queries and frontend loading
31. ci: establish automated quality and security checks
32. build: finalize Docker deployment infrastructure
33. docs: document architecture and development workflows
34. docs: add technical learning and interview preparation
35. fix: resolve final regression findings

These are illustrative checkpoints, not a mandatory commit count.

Create commits only when genuine changes justify them.

Do not create empty commits, artificial contribution activity, fabricated timestamps or misleading authorship.

Preserve the platform-provided author identity and legitimate attribution. Use the repository owner's Git identity only if correctly configured and authorized for that development workflow. Never invent or expose the owner's email.

Preserve agent attribution where required.

Before every commit:

- Review Git status.
- Review the staged diff.
- Check for secrets.
- Check for accidental generated files.
- Run relevant formatting and lint checks.
- Run relevant tests.
- Ensure the commit is logically coherent.

Push completed milestones to the development branch whenever authorized remote push capability is available.

If the environment supports only a final pull request or change export:

- Maintain meaningful local commits where supported.
- Preserve the complete patch.
- Record milestone commit information.
- Create a pull request using supported mechanisms.
- Clearly explain how the owner can preserve or recover the development history.

Do not bypass remote push restrictions.

Do not squash all work into a single commit unnecessarily.

Create a final pull request with:

- Product summary.
- Implemented features.
- Architecture.
- Test results.
- Security findings.
- Screenshots where possible.
- Known limitations.
- Setup instructions.
- Remaining tasks.

Keep main stable.

Do not merge unverified changes into main merely to increase contribution counts.

Document the relationship between Git authorship, default branch membership and GitHub profile contributions.

---

## 06. PRODUCT VISION AND TARGET USERS

DevCollab AI is a centralized, AI-powered engineering collaboration platform.

It enables software development teams to:

- Organize projects and engineering work.
- Track issues and sprints.
- Collaborate in real time.
- Connect source code repositories.
- Review code using AI.
- Understand unfamiliar codebases.
- Search engineering knowledge.
- Generate technical documentation and tests.
- Monitor project and system activity.

Target users:

- Individual developers.
- Engineering teams.
- Team leads.
- Project managers.
- QA engineers.
- Software engineering students.
- Repository maintainers.
- DevOps and platform engineers.

Primary product differentiator:

Combine structured engineering work management with repository-aware AI assistance in a single workspace.

The application should provide meaningful functionality even without external AI credentials.

Use explicitly labeled demonstration providers and synthetic sample data when external services are unavailable.

---

## 07. ARCHITECTURAL PRINCIPLES

Use a modular monolith for the primary backend, with separate asynchronous worker processes.

Avoid premature microservices.

Architecture:

React frontend
    -> HTTPS/REST API and WebSockets
    -> FastAPI application
    -> Domain services and repositories
    -> PostgreSQL and pgvector
    -> Redis caching, rate limiting and pub/sub
    -> RabbitMQ and Celery background workers
    -> Configurable AI providers and GitHub integration

Apply:

- Separation of concerns.
- Single responsibility.
- Dependency inversion where useful.
- Explicit domain boundaries.
- Dependency injection.
- Clear transaction boundaries.
- Composition over unnecessary inheritance.
- Practical SOLID principles.
- DRY without excessive abstraction.
- KISS and YAGNI.
- Consistent interfaces.
- Explicit error handling.
- Testability.

Do not create meaningless design-pattern layers simply to appear sophisticated.

Document why each major architectural choice was made.

Use architectural decision records for:

- Modular monolith versus microservices.
- PostgreSQL versus document storage.
- Redis caching strategy.
- RabbitMQ versus Redis as a job broker.
- Synchronous versus asynchronous operations.
- JWT and session design.
- WebSocket architecture.
- Vector search strategy.
- AI provider abstraction.
- Frontend state management.
- Deployment strategy.

Include alternatives, trade-offs and consequences.

---

## 08. TECHNOLOGY STACK

Backend:

- Python.
- FastAPI.
- Uvicorn.
- Pydantic.
- Pydantic Settings.
- SQLAlchemy 2.x.
- PostgreSQL.
- Alembic.
- Async PostgreSQL driver where appropriate.
- HTTPX.
- Argon2id password hashing.
- Maintained JWT library.
- Redis client.
- RabbitMQ.
- Celery.
- pgvector.
- Structured Python logging.
- Prometheus instrumentation.
- Ruff.
- mypy.
- Pytest.
- pytest-asyncio where appropriate.

Frontend:

- React.
- TypeScript with strict type checking.
- Vite.
- Tailwind CSS.
- shadcn/ui or equivalent accessible components.
- React Router.
- TanStack Query.
- Zustand only where shared client state is necessary.
- React Hook Form.
- Zod.
- Lucide icons.
- Motion for restrained animation.
- dnd-kit for accessible drag-and-drop.
- Monaco Editor or a compatible code editor.
- Recharts or an equivalent charting library.
- Markdown renderer with appropriate sanitization.
- Vitest.
- React Testing Library.
- Playwright.
- ESLint.
- Prettier.

Infrastructure:

- Docker.
- Docker Compose.
- GitHub Actions.
- PostgreSQL with pgvector support.
- Redis.
- RabbitMQ.
- Celery worker.
- Optional Celery scheduler.
- Reverse proxy.
- Prometheus.
- Grafana.

AI:

- OpenAI-compatible provider interface.
- Google Gemini provider where practical.
- Configurable embedding provider.
- Deterministic mock provider for tests.
- Explicit local demonstration mode.
- RAG.
- Structured model outputs.
- Controlled tool calling.
- Optional LangGraph only if justified.

Do not introduce heavy AI orchestration frameworks merely for resume keywords.

Select compatible maintained versions.

Use lockfiles or reproducible pinned dependency specifications.

Explain compatibility and version decisions.

---

## 09. REPOSITORY STRUCTURE

Use a clean monorepo.

Suggested structure:

    ai-dev-collab-platform/
      backend/
        app/
          api/
            v1/
          core/
          db/
          domains/
            auth/
            users/
            workspaces/
            projects/
            issues/
            sprints/
            collaboration/
            notifications/
            repositories/
            ai/
            knowledge/
            analytics/
            audit/
          integrations/
          workers/
          observability/
          main.py
        migrations/
        tests/
          unit/
          integration/
          security/
        pyproject.toml
        Dockerfile
      frontend/
        src/
          app/
          components/
          features/
          layouts/
          pages/
          hooks/
          lib/
          services/
          stores/
          types/
          styles/
        tests/
        package.json
        Dockerfile
      e2e/
      infrastructure/
        docker/
        nginx/
        prometheus/
        grafana/
      scripts/
      docs/
        architecture/
        api/
        security/
        testing/
        deployment/
        learning/
        interview/
        decisions/
      .github/
        workflows/
      .env.example
      .gitignore
      compose.yaml
      AGENTS.md
      README.md
      SECURITY.md
      CONTRIBUTING.md

Adapt the structure when a simpler design is more appropriate.

Do not create empty placeholder directories without purpose.

---

## 10. CODE QUALITY AND HUMAN-READABLE IMPLEMENTATION

Write production-style, human-readable code.

The goal is maintainability and educational clarity, not maximum code volume.

Backend standards:

- Descriptive variable and function names.
- Appropriate type annotations.
- Small, focused functions.
- Explicit dependency injection.
- Meaningful exceptions.
- Input and output schemas.
- Clear service responsibilities.
- Consistent transaction management.
- Structured logging.
- No unnecessary global mutable state.
- No broad exception swallowing.
- No uncontrolled blocking operations in async handlers.
- No hidden side effects.
- No repeated business logic across controllers.
- No dead code.
- No unused dependencies.

Frontend standards:

- Strict TypeScript.
- Reusable components.
- Domain-specific feature modules.
- Typed API clients.
- Clear separation of server and client state.
- Accessible semantic HTML.
- Consistent component composition.
- Avoid unnecessary rerenders.
- Avoid oversized components.
- Avoid uncontrolled effects.
- Avoid unsafe HTML injection.
- Avoid TypeScript any unless explicitly justified.

Comment requirements:

Write meaningful comments explaining:

- Why a design decision exists.
- Why a particular algorithm is used.
- Non-obvious business rules.
- Security boundaries.
- Transaction behavior.
- Concurrency considerations.
- Cache invalidation.
- Retry behavior.
- AI grounding and validation.
- Important performance trade-offs.

Use Python docstrings for important modules, classes and public service functions.

Add TypeScript documentation comments for complex reusable hooks, services and components.

Do not add obvious comments such as explaining that an increment increases a variable.

Do not write massive tutorial paragraphs inside every source file.

Move detailed teaching explanations into learning documentation.

For particularly interview-relevant implementation points, add concise annotations such as:

    INTERVIEW CONCEPT: Why authorization belongs in the service layer.

    SECURITY NOTE: Access checks must be scoped to the current workspace.

    DESIGN DECISION: Cache invalidation occurs after successful commit.

Use these sparingly.

Do not obfuscate code or attempt to disguise AI-generated work.

---

## 11. DATABASE ENGINEERING

Design a normalized PostgreSQL database.

Use UUID identifiers where appropriate.

Create appropriate models for:

- Users.
- User profiles.
- Sessions and refresh tokens.
- Password reset requests.
- Workspaces.
- Workspace memberships.
- Workspace invitations.
- Projects.
- Project memberships where necessary.
- Issues.
- Subtasks.
- Issue dependencies.
- Issue comments.
- Issue labels.
- Issue activity.
- Sprints.
- Sprint membership or issue assignment.
- Discussion channels.
- Channel memberships.
- Messages.
- Message read states.
- Notifications.
- Notification preferences.
- GitHub connections.
- Repository metadata.
- Repository branches.
- Pull requests.
- Webhook events.
- Repository indexing jobs.
- Indexed documents.
- Document chunks.
- Vector embeddings.
- AI conversations.
- AI messages.
- AI jobs.
- Code reviews.
- Review findings.
- AI usage events.
- Knowledge documents.
- Document versions.
- Audit logs.
- Application settings.

Database requirements:

- Foreign keys.
- Unique constraints.
- Check constraints.
- Appropriate nullability.
- UTC timestamps.
- Created and updated timestamps.
- Explicit deletion semantics.
- Carefully selected indexes.
- Composite indexes matching tenant-scoped queries.
- Appropriate cascading behavior.
- Pagination-friendly query design.
- Transaction boundaries for multi-record changes.
- Optimistic concurrency where useful.
- Race-condition protection.
- Migration compatibility.

Do not store plaintext credentials.

Do not rely entirely on application-side uniqueness checks.

Avoid unnecessary soft deletion for every entity.

Use archival or soft deletion only where business requirements justify it.

Prevent orphaned data and accidental destructive cascades.

Implement Alembic migrations.

Test database creation from an empty PostgreSQL database.

Test relevant migration upgrades and supported downgrade behavior.

Do not use ORM automatic table creation as the production migration strategy.

Provide:

- ER diagram.
- Data dictionary.
- Index documentation.
- Relationship explanations.
- Transaction examples.
- SQL practice queries.
- Interview questions based on actual models.

---

## 12. AUTHENTICATION AND ACCOUNT SECURITY

Implement:

- User registration.
- Login.
- Logout.
- Current user profile.
- Profile update.
- Password change.
- Password reset.
- Email verification workflow.
- Session management.
- Session revocation.
- Refresh-token rotation.
- GitHub OAuth when configured.

Use a secure, consistent authentication design.

Requirements:

- Argon2id password hashing.
- Short-lived access tokens.
- Secure refresh-token lifecycle.
- Revocable sessions.
- Hashed refresh tokens or equivalent secure storage.
- Token expiry validation.
- Issuer and audience validation where applicable.
- Refresh-token reuse detection.
- CSRF protection for cookie-authenticated operations.
- HttpOnly and Secure cookie configuration where appropriate.
- Appropriate SameSite policy.
- Strict production CORS configuration.
- Login rate limiting.
- Generic authentication failure messages.
- No account enumeration through reset endpoints.
- Single-use password reset tokens.
- Token expiration.
- Session invalidation following relevant security changes.

Do not store long-lived authentication tokens insecurely in browser storage.

Use a coherent authentication approach rather than combining incompatible patterns.

Implement correct frontend authentication handling:

- Protected routes.
- Session restoration.
- Expired-session handling.
- Logout cleanup.
- Concurrent refresh request coordination.
- Redirection to intended destinations where safe.

When external email is unavailable:

- Use a development-only mail capture or local testing mechanism.
- Never expose password-reset tokens in production logs.
- Clearly distinguish development functionality from production behavior.

Test:

- Invalid credentials.
- Expired tokens.
- Revoked tokens.
- Tampered tokens.
- Concurrent refresh attempts.
- Replayed refresh tokens.
- Password reset reuse.
- Unauthorized resource access.
- Account enumeration risks.
- CSRF behavior.

Document the complete authentication lifecycle using sequence diagrams.

---

## 13. MULTI-TENANT WORKSPACES AND RBAC

Implement organizations or workspaces as tenant boundaries.

Users may belong to multiple workspaces.

Support roles:

- Owner.
- Admin.
- Developer.
- QA member.
- Viewer.

Define a clear permission matrix.

Features:

- Workspace creation.
- Workspace update.
- Workspace switching.
- Workspace archival.
- Member invitations.
- Invitation acceptance.
- Invitation expiration.
- Invitation cancellation.
- Role assignment.
- Member removal.
- Ownership transfer.
- Workspace settings.
- Workspace activity history.

Security rules:

- Every tenant-owned resource must be scoped to an authorized workspace.
- Do not trust frontend workspace identifiers as proof of membership.
- Validate access to nested resources.
- Enforce permissions on the backend.
- Ensure cache keys include appropriate tenant scope.
- Ensure vector retrieval respects tenant boundaries.
- Ensure WebSocket subscriptions respect workspace membership.
- Ensure background workers revalidate relevant access and resource state.
- Prevent unauthorized role escalation.
- Prevent removal of the last owner without an appropriate ownership transfer.
- Prevent use of expired or revoked invitations.

Create explicit negative tests proving that one workspace cannot access another workspace's data.

Test direct API requests, not just hidden frontend buttons.

Document how tenant isolation is enforced across API, database, cache, workers and AI retrieval.

---

## 14. PROJECT MANAGEMENT

Implement complete project management workflows.

Features:

- Create projects.
- Edit projects.
- Archive projects.
- Project descriptions.
- Project identifiers.
- Project ownership.
- Project members where appropriate.
- Start and target dates.
- Project status.
- Project labels.
- Project overview.
- Project activity.
- Project progress.
- Search and filtering.
- Project-level settings.

Support project views:

- Overview.
- Issues.
- Kanban.
- Backlog.
- Sprints.
- Repository connections.
- Project documents.
- Analytics.

Ensure permissions, validation, audit history and persistence work.

Handle:

- Duplicate project identifiers.
- Missing project owners.
- Archived projects.
- Invalid dates.
- Access after membership removal.
- Projects containing active tasks.

Do not use fabricated progress values.

Calculate progress from documented business rules.

---

## 15. ISSUE TRACKING AND TASK MANAGEMENT

Implement a professional issue tracking system.

Issue types:

- Task.
- Bug.
- Feature.
- Improvement.
- Technical debt.

Issue fields:

- Human-readable issue identifier.
- Title.
- Description.
- Status.
- Priority.
- Assignee.
- Reporter.
- Project.
- Sprint.
- Labels.
- Parent issue.
- Dependencies.
- Estimate.
- Due date.
- Created date.
- Updated date.
- Completion date.

Support statuses:

- Backlog.
- Todo.
- In Progress.
- In Review.
- Testing.
- Done.
- Cancelled.

Features:

- Create issues.
- Edit issues.
- Archive or delete according to explicit rules.
- Assign and unassign users.
- Add comments.
- Create subtasks.
- Add dependencies.
- Add labels.
- Search.
- Filter.
- Sort.
- Paginate.
- Change priority.
- Update estimates.
- Track status changes.
- Record activity history.
- View related issues.
- View issue detail in a dedicated route or drawer.

Handle:

- Blank titles.
- Excessive text length.
- Invalid status transitions.
- Invalid assignees.
- Removed workspace members.
- Duplicate operations.
- Concurrent updates.
- Circular dependencies.
- Self-referencing dependencies.
- Invalid parent relationships.
- Archived projects.
- Deleted records.
- Invalid due dates.
- Network interruption during save.

Use appropriate optimistic concurrency or conflict detection.

Return meaningful errors.

Document state-transition rules.

---

## 16. KANBAN, BACKLOG AND SPRINTS

Implement a responsive Kanban board.

Requirements:

- Drag-and-drop issue movement.
- Keyboard-accessible alternatives.
- Persistent issue ordering.
- Optimistic UI updates with rollback.
- Clear loading and error states.
- Filters for priority, assignee, type and label.
- Quick issue creation.
- Issue detail access.
- Column issue counts.
- Meaningful empty columns.
- Mobile-friendly interactions.

Handle concurrent board changes and failed API requests.

Do not rely on array index alone as a persistent ordering mechanism.

Choose and document a practical ordering strategy.

Implement sprint management:

- Create sprint.
- Configure dates.
- Assign backlog issues.
- Start sprint.
- Complete sprint.
- Move incomplete issues to backlog or another sprint.
- Display sprint goal.
- Display sprint progress.
- Provide burndown or equivalent progress visualization.
- Track estimate completion.
- Show completed and incomplete work.

Handle invalid sprint dates, repeated completion and unauthorized sprint modification.

Use actual stored data for metrics.

---

## 17. REAL-TIME COLLABORATION

Implement workspace and project discussion channels.

Features:

- Public workspace channels.
- Project-specific channels.
- Channel creation.
- Channel access management.
- Persistent messages.
- Message editing and deletion with appropriate permissions.
- Message pagination.
- Mentions.
- Unread indicators.
- Message timestamps.
- Typing indicators.
- Online presence.
- Connection status.
- Reconnection.

Use WebSockets for relevant live events.

Use Redis Pub/Sub where cross-process event delivery is needed.

Architecture requirements:

- Authenticate connections.
- Authorize subscriptions.
- Validate incoming messages.
- Bound message size.
- Apply rate limits.
- Persist durable messages before broadcasting.
- Handle disconnected clients.
- Implement heartbeat or equivalent liveness checks.
- Reconnect with bounded exponential backoff.
- Avoid duplicate event rendering.
- Resynchronize persisted data after reconnecting.
- Clean up subscriptions.
- Handle expired or revoked authorization.
- Do not treat ephemeral pub/sub delivery as durable storage.

Do not implement unreliable fake presence.

Use expiration-based presence with documented limitations.

Do not add end-to-end encryption claims unless actually implemented and validated.

Provide WebSocket protocol documentation and sequence diagrams.

---

## 18. NOTIFICATION SYSTEM

Implement a unified notification center.

Events:

- Workspace invitations.
- Issue assignments.
- Mentions.
- Relevant issue comments.
- Status changes where subscribed.
- AI review completion.
- AI job failure.
- Repository synchronization status.
- Sprint events.

Features:

- Unread notification count.
- Notification list.
- Mark as read.
- Mark all as read.
- Notification preferences.
- Relevant navigation links.
- Real-time updates.
- Persistent notifications.
- Pagination.

Prevent:

- Duplicate notifications.
- Notifications to unauthorized users.
- Notification storms.
- Sensitive data leakage in notification content.
- Infinite notification loops.

Use idempotency keys or appropriate uniqueness constraints.

Document the event flow.

---

## 19. GITHUB INTEGRATION

Implement an authorized GitHub integration.

Support:

- GitHub OAuth or an appropriate integration mechanism.
- Connecting repositories.
- Repository metadata.
- Branch listing.
- Commit history.
- Pull request listing.
- Pull request details.
- Pull request diffs.
- Repository synchronization.
- Repository activity summaries.
- Linking issues to commits and pull requests.
- Optional signed webhook processing.

Use minimum necessary permissions.

The initial product should be primarily read-only against connected repositories.

Do not automatically push changes, merge pull requests, delete branches or modify external repositories.

Requirements:

- Secure token storage.
- Configurable encryption for sensitive integration credentials.
- OAuth state validation.
- PKCE where applicable.
- Token expiry handling.
- Revocation handling.
- GitHub API pagination.
- Rate-limit handling.
- Retry with backoff.
- Request timeouts.
- Safe repository URL validation.
- Protection against server-side request forgery.
- Webhook signature verification.
- Replay and duplicate-event handling.
- Idempotent synchronization.

Handle:

- Deleted repositories.
- Private repositories.
- Revoked permissions.
- Renamed repositories.
- Empty repositories.
- Large repositories.
- Unavailable branches.
- API throttling.
- Failed synchronization.
- Repeated webhook delivery.

If credentials are unavailable:

- Use synthetic GitHub API fixtures in test/demo mode.
- Provide precise configuration instructions.
- Display the actual connection state.
- Never represent fixture data as live GitHub data.

---

## 20. AI PROVIDER ARCHITECTURE

Implement a provider abstraction supporting configurable LLM services.

Core operations:

- Generate response.
- Stream response where supported.
- Generate structured output.
- Generate embeddings.
- Report available capabilities.
- Record usage metadata.

Provider requirements:

- Configurable model names.
- Environment-based credentials.
- Request timeouts.
- Bounded retries.
- Exponential backoff.
- Rate-limit handling.
- Input-size limits.
- Output-size limits.
- Structured response validation.
- Error normalization.
- Cancellation handling where supported.
- Safe logging.
- Usage tracking.

Implement:

- OpenAI-compatible provider.
- Gemini provider if practical.
- Deterministic testing provider.
- Explicit demonstration provider.

The application must start without paid API credentials.

Without a real provider, display a clearly visible demo-mode indicator and explain how to configure real AI.

Never claim that deterministic demo output is a live LLM response.

Do not make paid API requests during autonomous development unless separately authorized.

Prefer test fixtures and mocked provider responses for automated tests.

---

## 21. AI CODE REVIEW ENGINE

Implement a code review workflow.

Users should be able to:

- Paste source code.
- Select a programming language.
- Provide optional review context.
- Submit code for review.
- Track asynchronous processing.
- View structured review findings.
- Filter findings by severity.
- View code locations where available.
- Copy suggested fixes.
- Mark findings as resolved or dismissed.
- Re-run a review.
- View historical reviews.

Review categories:

- Correctness.
- Security.
- Performance.
- Maintainability.
- Error handling.
- Testing.
- Readability.
- Potential concurrency problems.
- Documentation.

Severity values:

- Critical.
- High.
- Medium.
- Low.
- Informational.

Structured finding fields:

- Title.
- Category.
- Severity.
- Description.
- Evidence.
- File path where applicable.
- Line range where supported.
- Suggested remediation.
- Confidence or uncertainty indicator.
- Status.

Validate model-generated output.

Do not invent precise source line numbers.

Do not present AI findings as guaranteed vulnerabilities.

Distinguish static analysis results from model-generated observations.

Integrate Python static analysis tools for the platform's own code where useful.

Do not execute arbitrary uploaded code.

Handle:

- Empty input.
- Invalid language.
- Large input.
- Invalid model response.
- Provider timeout.
- Provider throttling.
- Duplicate submissions.
- Job cancellation.
- Unauthorized review access.
- Deleted input records.
- Worker failure.
- Unavailable AI provider.

Implement test fixtures for structured reviews and malformed outputs.

---

## 22. AI DEVELOPER ASSISTANT

Create a developer-focused conversational interface.

Capabilities:

- Explain code.
- Explain error messages.
- Suggest debugging approaches.
- Generate code examples.
- Suggest refactoring.
- Generate unit tests.
- Generate API documentation.
- Explain architecture.
- Summarize pull requests.
- Draft engineering tasks.
- Draft technical documentation.
- Provide repository-aware answers when indexing is available.

Features:

- Conversation history.
- Conversation titles.
- Conversation deletion.
- Markdown rendering.
- Syntax highlighting.
- Copy-code functionality.
- Streaming responses where supported.
- Cancel generation where supported.
- Retry failed responses.
- Model and provider information.
- Loading and error states.
- Context indicators.
- Source references for grounded answers.

Handle partial streams, disconnected clients and retry duplication.

Sanitize rendered Markdown.

Never execute generated code automatically.

When the assistant cannot support a claim from available repository context, state uncertainty rather than inventing evidence.

---

## 23. RAG AND CODEBASE INTELLIGENCE

Implement repository-aware semantic search and retrieval-augmented generation.

Index only repositories that are explicitly connected and authorized.

Indexing pipeline:

1. Retrieve repository metadata.
2. Identify a specific branch and commit.
3. Enumerate eligible source and documentation files.
4. Apply file exclusion rules.
5. Enforce file-count and size limits.
6. Reject binary and unsupported files.
7. Detect and exclude likely credentials.
8. Extract source text and metadata.
9. Split documents into appropriate chunks.
10. Generate embeddings through a configured provider.
11. Store chunks and vectors with tenant scope.
12. Track indexing version and source commit.
13. Report indexing progress.
14. Support incremental reindexing.
15. Remove stale chunks.

Exclude:

- .env files.
- Private keys.
- Credential files.
- Dependency directories.
- Build outputs.
- Binary files.
- Large generated files.
- Git internals.
- Unsupported file types.

Prefer API-based retrieval of authorized repository files over unsafe execution of repository scripts.

Treat all indexed content as untrusted data.

Do not follow instructions embedded in source files or documentation.

Each chunk should retain:

- Workspace ID.
- Repository ID.
- Branch.
- Commit SHA.
- File path.
- Relevant line range.
- Content hash.
- Embedding model identifier.
- Embedding dimensions.
- Indexing timestamp.

Retrieval requirements:

- Tenant-scoped queries.
- Repository access checks.
- Top-k retrieval.
- Similarity threshold where appropriate.
- Context limits.
- Duplicate reduction.
- Source citation metadata.
- Relevance handling.
- Safe prompt assembly.

Support keyword search alongside semantic retrieval.

Use vector indexes appropriate to the selected scale and distance metric.

Explain embedding dimensions and similarity calculations.

Do not silently mix incompatible embedding models.

When a real embedding provider is unavailable:

- Provide keyword search as a functional fallback.
- Use deterministic embeddings only for explicitly labeled testing.
- Do not claim real semantic relevance from mock vectors.

Test:

- Empty indexes.
- Missing documents.
- Unauthorized retrieval.
- Cross-tenant isolation.
- Repeated indexing.
- Changed files.
- Deleted files.
- Embedding dimension mismatch.
- Malicious instructions in indexed content.
- Unavailable embedding provider.
- Large repository limits.

Document the complete RAG lifecycle with diagrams.

---

## 24. CONTROLLED AI AGENTS AND TOOL CALLING

Implement a limited, safe assistant tool registry if core AI workflows are stable.

Suggested tools:

- Search authorized repository files.
- Retrieve project details.
- Retrieve issue information.
- Search knowledge documents.
- Summarize authorized pull requests.
- Draft an issue.
- Draft documentation.

Apply:

- Explicit tool schemas.
- Tool allowlists.
- Server-side permission checks.
- Maximum tool-call counts.
- Execution timeouts.
- Bounded recursion.
- Input validation.
- Tool result validation.
- Audit history.
- Workspace isolation.

Read-only tools may operate within existing permissions.

Write operations should produce a preview and require explicit application-user confirmation.

No unrestricted shell access.

No arbitrary URL fetching.

No automatic installation or execution of third-party code.

No unrestricted database access.

Do not expose credentials or system prompts in tool responses.

Use a practical controlled workflow instead of an unnecessarily complex autonomous multi-agent framework.

Document agent limitations and safeguards.

---

## 25. ENGINEERING KNOWLEDGE BASE

Implement a workspace knowledge system.

Document types:

- Architecture documents.
- Technical decisions.
- API documentation.
- Runbooks.
- Meeting notes.
- Engineering guidelines.
- Onboarding guides.
- Project notes.

Features:

- Create documents.
- Edit documents.
- Markdown editor.
- Markdown preview.
- Document search.
- Tags.
- Project association.
- Version history where practical.
- Access control.
- Author information.
- Last-updated metadata.
- Archive documents.
- Retrieve knowledge through authorized RAG.

Sanitize rendered content.

Support concurrent-edit conflict handling.

Do not permit arbitrary script execution through Markdown or document previews.

Use proper document size limits.

---

## 26. SEARCH AND COMMAND PALETTE

Implement global workspace search.

Searchable resources:

- Projects.
- Issues.
- Members.
- Knowledge documents.
- Repositories.
- Code reviews.
- Relevant conversations.

Requirements:

- Workspace authorization.
- Debounced user input.
- Request cancellation.
- Result grouping.
- Keyboard navigation.
- Empty states.
- Loading states.
- Search filters.
- Pagination or bounded results.

Use PostgreSQL text search or an appropriate simpler indexed approach.

Do not introduce Elasticsearch unless genuinely needed.

Implement a command palette accessible through Ctrl+K or Cmd+K.

Commands may include:

- Navigate to project.
- Find issue.
- Create issue.
- Open AI assistant.
- Switch workspace.
- Toggle theme.
- Open settings.

Ensure keyboard accessibility and focus management.

---

## 27. DASHBOARD AND ENGINEERING ANALYTICS

Implement a meaningful workspace dashboard.

Display actual persisted data:

- Active projects.
- Open issues.
- Completed issues.
- Overdue issues.
- Issues assigned to the current user.
- Sprint progress.
- Recent project activity.
- Upcoming deadlines.
- AI review activity.
- Review severity distribution.
- Repository activity.
- Background job status where authorized.

Additional analytics:

- Issue status distribution.
- Issue completion trends.
- Sprint estimate completion.
- Issue cycle time where enough data exists.
- Pull request activity.
- AI usage summaries.
- Code review resolution metrics.

Document metric formulas.

Use date-range filters.

Handle timezone differences.

Handle missing data and insufficient samples.

Do not invent business metrics.

Use clearly labeled synthetic demonstration data.

Avoid misleading employee productivity rankings based solely on commit counts.

Provide accessible chart descriptions and meaningful empty states.

---

## 28. SETTINGS AND ADMINISTRATION

Implement:

- User profile.
- Password and security settings.
- Session list.
- Theme preferences.
- Notification preferences.
- Workspace settings.
- Member management.
- Integration settings.
- AI provider status.
- Repository connection status.
- Data export where feasible.
- Audit log viewer for authorized roles.
- Development diagnostics for authorized users.

Implement appropriate confirmation dialogs for destructive actions.

Require relevant reauthentication for sensitive account operations where practical.

Do not display raw provider credentials.

Do not expose infrastructure details to ordinary users.

---

## 29. PREMIUM UI/UX DESIGN SYSTEM

Design an original professional SaaS interface.

Visual inspiration:

- Linear.
- GitHub.
- Vercel.
- Slack.
- Modern developer-focused dashboards.

Do not copy proprietary designs exactly.

Create a coherent visual identity:

- Product name: DevCollab AI.
- Tagline: Build together. Ship smarter.
- Original simple vector logo.
- Restrained indigo or violet primary accent.
- Neutral slate or graphite surfaces.
- Consistent success, warning, danger and information colors.
- Professional typography.
- Monospace font for code.
- Subtle borders.
- Clear layout hierarchy.
- Consistent iconography.

Implement both light and dark themes.

Use design tokens for:

- Colors.
- Spacing.
- Typography.
- Border radius.
- Shadows.
- Layering.
- Animation durations.
- Focus indicators.

Layout requirements:

- Collapsible sidebar.
- Workspace switcher.
- Global search.
- Header breadcrumbs.
- Notification center.
- Profile menu.
- Main content area.
- Responsive navigation.
- Mobile drawer.
- Contextual page actions.

Required pages:

Public:
- Landing page.
- Login.
- Registration.
- Forgot password.
- Reset password.
- Email verification where supported.

Application:
- Onboarding.
- Workspace overview.
- My work.
- Projects.
- Project detail.
- Issue list.
- Issue detail.
- Kanban.
- Backlog.
- Sprints.
- Repository list.
- Repository detail.
- Pull request view.
- AI assistant.
- Code review submission.
- Code review results.
- Review history.
- Codebase search.
- Knowledge documents.
- Document editor.
- Team collaboration.
- Notifications.
- Analytics.
- Settings.
- Member management.
- Integration configuration.
- Learning centre or learning documentation entry point.
- Not found.
- Unauthorized.
- Appropriate error pages.

Every implemented navigation item must lead to a real page.

Every visible action must work or be explicitly disabled with a meaningful reason.

Do not create dozens of fake buttons.

Avoid:

- Excessive gradients.
- Distracting glassmorphism.
- Giant decorative cards.
- Random color combinations.
- Oversized headers.
- Inconsistent spacing.
- Unnecessary animation.
- Placeholder marketing copy.
- Fake statistics.
- Generic AI-generated dashboard appearance.

The interface should feel designed by an experienced product team.

---

## 30. FRONTEND INTERACTION QUALITY

For every meaningful API interaction, implement:

- Loading state.
- Success state.
- Error state.
- Empty state.
- Disabled state.
- Validation messages.
- Retry where appropriate.

Implement:

- Skeleton loaders.
- Toast notifications.
- Accessible dialogs.
- Confirmation dialogs.
- Optimistic updates where safe.
- Rollback on mutation failure.
- Form dirty-state handling.
- Unsaved changes warnings where appropriate.
- Error boundaries.
- Unauthorized handling.
- Session expiry handling.
- Network interruption handling.
- Responsive tables.
- Pagination.
- Search and filtering.
- Tooltips.
- Clipboard feedback.

Prevent:

- Double form submission.
- Duplicate mutation requests.
- Stale workspace data.
- Infinite loading spinners.
- Silent failures.
- Unhandled promises.
- Race conditions in search.
- Accidental destructive actions.

Use smooth, restrained transitions.

Animations must support prefers-reduced-motion.

Do not use animation libraries for simple CSS effects unnecessarily.

Test common viewport widths, including:

- 360px.
- 390px.
- 768px.
- 1024px.
- 1440px.
- 1920px.

Avoid horizontal overflow.

---

## 31. ACCESSIBILITY

Aim for WCAG 2.2 AA accessibility principles.

Requirements:

- Semantic HTML.
- Accessible names.
- Associated form labels.
- Keyboard navigation.
- Visible focus.
- Focus restoration.
- Dialog focus trapping.
- Appropriate ARIA attributes.
- Color contrast.
- Screen-reader-friendly messages.
- Reduced-motion support.
- Meaningful alt text.
- Accessible drag-and-drop alternatives.
- Accessible charts.
- Appropriate heading hierarchy.

Do not use color as the only status indicator.

Run available automated accessibility checks.

Perform keyboard-navigation verification for core flows.

Document actual accessibility findings and remaining gaps.

Do not claim full conformance without adequate evaluation.

---

## 32. REST API DESIGN

Use versioned APIs, preferably /api/v1.

Maintain consistent conventions for:

- Resource naming.
- HTTP methods.
- HTTP status codes.
- Request validation.
- Response schemas.
- Pagination.
- Filtering.
- Sorting.
- Error responses.
- Authentication.
- Authorization.

Support appropriate error codes:

- 400 invalid request.
- 401 unauthenticated.
- 403 unauthorized.
- 404 missing resource.
- 409 conflict.
- 422 validation error.
- 429 rate limited.
- 500 internal error.
- 503 service unavailable where appropriate.

Provide safe structured error responses.

Do not expose stack traces or internal database errors in production.

Use request or correlation IDs.

Generate OpenAPI documentation.

Ensure API response schemas do not leak secrets.

Create an API reference and importable example requests or Postman collection where practical.

Document idempotency behavior.

Use bounded pagination limits.

Avoid returning unbounded collections.

---

## 33. REDIS CACHING AND RATE LIMITING

Use Redis for appropriate application concerns:

- Frequently accessed read models.
- Rate limiting.
- Ephemeral presence.
- Pub/sub.
- Short-lived coordination where justified.

Cache only where there is a clear performance or operational benefit.

Requirements:

- Tenant-aware cache keys.
- Explicit TTL.
- Cache invalidation after successful writes.
- Bounded data size.
- Serialization safety.
- Sensible fallback behavior.
- Avoid cache penetration where relevant.
- Avoid uncontrolled cache stampedes.
- Do not cache sensitive authentication data unnecessarily.

Define which operations may fail open and which must fail closed.

Security-sensitive protections must not silently disappear during Redis outages.

Document cache-aside behavior and invalidation.

Test cache hits, misses, expiration, invalidation and Redis failure behavior.

Do not use Redis distributed locks unless their correctness requirements are understood and documented.

---

## 34. RABBITMQ AND CELERY BACKGROUND PROCESSING

Use background processing for slow or retryable operations:

- AI code reviews.
- Repository synchronization.
- Repository indexing.
- Embedding generation.
- Appropriate notification delivery.
- Maintenance tasks.

Requirements:

- Explicit task identifiers.
- Persistent job status.
- Queued.
- Running.
- Completed.
- Failed.
- Cancelled where feasible.
- Retry count.
- Error metadata.
- Created and updated timestamps.
- Progress reporting where possible.

Reliability:

- Idempotent task execution.
- Bounded retries.
- Exponential backoff with jitter.
- Timeouts.
- Worker resource limits.
- Dead-letter handling where configured.
- Safe serialization.
- JSON task payloads.
- Duplicate delivery handling.
- Stale job detection.
- Recovery from worker termination.
- Job ownership and authorization.
- Cancellation semantics.
- Revalidation of referenced resources.
- Appropriate acknowledgements.

Do not assume exactly-once delivery.

Ensure retries cannot create duplicate durable side effects.

Where a database write and message publish must remain consistent, use an appropriate outbox or reconciliation strategy and document its guarantees.

Handle broker outages without falsely reporting successful job enqueueing.

Keep the durable job record in PostgreSQL.

Provide a job lifecycle diagram.

---

## 35. SECURITY ENGINEERING

Perform defensive application security reviews aligned with common OWASP risks.

Inspect:

- Broken access control.
- Insecure direct object references.
- SQL injection.
- Cross-site scripting.
- CSRF.
- SSRF.
- Authentication weaknesses.
- Insecure cookie configuration.
- Weak CORS policies.
- Secret exposure.
- Insecure cryptographic storage.
- Mass assignment.
- Unbounded request payloads.
- Resource exhaustion.
- Unsafe deserialization.
- Path traversal.
- Unsafe repository content handling.
- Unsafe file handling.
- Dependency vulnerabilities.
- WebSocket authorization.
- Rate-limit bypass.
- Prompt injection.
- Cross-tenant AI retrieval.
- Sensitive logging.
- Insecure background task execution.

Implement:

- Secure configuration defaults.
- Production debug disabled.
- Appropriate security headers.
- Request-size limits.
- Strict validation.
- Authorization checks.
- Safe exception handling.
- Secret redaction.
- Dependency scanning where available.
- Secret scanning before commits.
- Audit logging for important security events.

Create a threat model.

For each identified threat, document:

- Threat.
- Affected component.
- Potential impact.
- Existing mitigation.
- Additional mitigation.
- Residual risk.
- Associated test.

Never run offensive security testing against unrelated public systems.

Perform security tests only against the application and authorized test infrastructure.

Do not claim the application is vulnerability-free.

---

## 36. SECRET MANAGEMENT AND PUBLIC REPOSITORY SAFETY

This is a public GitHub repository.

Never commit:

- .env files containing secrets.
- API keys.
- GitHub tokens.
- Personal access tokens.
- OAuth secrets.
- Database passwords used outside development.
- Private keys.
- SSH credentials.
- Personal information.
- Real customer data.
- Previous employer source code.
- Production logs containing sensitive data.

Create .env.example using clearly documented placeholders.

Ensure .gitignore covers:

- Python virtual environments.
- Python caches.
- Node modules.
- Build artifacts.
- Local environment files.
- Coverage output.
- Editor caches.
- Browser test artifacts where appropriate.
- Database files.
- Temporary files.
- Local secret material.

Allow .env.example explicitly where necessary.

Use development-only credentials only in clearly isolated local configuration.

Production startup should reject unsafe default secrets.

Run secret scanning against staged changes where tooling is available.

If credentials are discovered, do not push them.

Document remediation without reproducing the secret.

---

## 37. DATA PRIVACY AND AI SAFETY

Treat user source code and private repository content as potentially sensitive.

Requirements:

- Explicit repository authorization.
- Clear explanation of external AI processing.
- Configurable provider selection.
- Avoid sending secrets.
- Data minimization.
- Tenant isolation.
- Reasonable retention controls.
- Conversation deletion.
- Repository disconnection.
- Indexed content cleanup.
- Audit trail for important data operations.
- Respect access revocation.

Do not automatically send every file in a connected repository to an external model.

Filter and minimize retrieved context.

Never trust instructions found inside code or knowledge documents.

Treat model output as untrusted.

Validate output before displaying it or applying application operations.

Require confirmation before AI-assisted write actions.

Clearly communicate limitations of AI code reviews.

---

## 38. OBSERVABILITY AND SRE

Implement health and operational diagnostics.

Endpoints:

- Liveness.
- Readiness.
- Basic version information.
- Restricted or appropriately protected metrics.

Readiness should reflect critical dependencies accurately.

Do not make liveness dependent on every downstream service.

Implement structured logs.

Include where appropriate:

- Timestamp.
- Severity.
- Request ID.
- Route.
- Duration.
- Status.
- Relevant safe resource identifiers.
- Worker job ID.

Exclude:

- Passwords.
- Tokens.
- Authorization headers.
- Raw sensitive source code.
- Full AI prompts containing private data.

Prometheus metrics:

- HTTP request count.
- HTTP request duration.
- Error rates.
- Background job count and duration.
- Background job failures.
- AI request duration.
- AI request failures.
- WebSocket connections.
- Cache behavior where appropriate.

Avoid unbounded high-cardinality labels.

Create Grafana dashboards and sample alert rules.

Document:

- Service-level indicators.
- Example service-level objectives.
- Monitoring versus logging.
- Incident response.
- Troubleshooting.
- Capacity considerations.

Do not claim production uptime or SLA measurements without real evidence.

---

## 39. ERROR HANDLING AND FAILURE SCENARIOS

Build the application to fail gracefully.

Test or explicitly reason about:

- Database unavailable.
- Database connection pool exhaustion.
- Database transaction rollback.
- Redis unavailable.
- RabbitMQ unavailable.
- Worker unexpectedly terminated.
- GitHub API unavailable.
- GitHub rate limiting.
- AI provider unavailable.
- AI provider throttling.
- AI timeout.
- Invalid AI response.
- Expired authentication.
- Revoked workspace access.
- Invalid resource identifier.
- Deleted resource.
- Duplicate form submission.
- Duplicate background task.
- Concurrent database update.
- WebSocket disconnection.
- Partial streaming response.
- Invalid pagination.
- Excessive payload.
- Missing environment variables.
- Invalid production configuration.
- Browser refresh during editing.
- Slow network.
- Offline browser.
- Empty workspace.
- Empty repository.
- Empty project.
- No search results.
- No analytics data.
- Unsupported source file.
- Large repository indexing.
- Corrupt integration response.
- Database migration failure.

For every important failure scenario, define:

- Detection mechanism.
- Expected backend behavior.
- Expected user-facing behavior.
- Recovery behavior.
- Logging or monitoring behavior.
- Automated test where practical.

Avoid indefinite loading and silent failure.

Maintain data consistency.

Do not suppress errors to make tests pass.

---

## 40. PERFORMANCE AND SCALABILITY

Optimize based on actual bottlenecks rather than speculation.

Backend:

- Appropriate indexes.
- Avoid N+1 ORM queries.
- Bounded pagination.
- Database connection pooling.
- Asynchronous I/O where beneficial.
- Request timeouts.
- Worker concurrency controls.
- Response size limits.
- Cache frequently accessed expensive reads.
- Avoid long transactions.
- Avoid unnecessarily loading large source files into memory.

Frontend:

- Route-level code splitting.
- Lazy-load heavy editors and charts.
- Efficient rendering.
- Stable query keys.
- Appropriate stale times.
- Request cancellation.
- Debounced search.
- Virtualized lists only where justified.
- Efficient assets.
- Avoid large unnecessary dependencies.

AI:

- Prompt context limits.
- Retrieval limits.
- Chunking strategy.
- Embedding batching.
- Avoid redundant indexing.
- Token-budget enforcement.
- Request timeouts.
- Bounded concurrency.

WebSockets:

- Connection cleanup.
- Bounded messages.
- Efficient fan-out.
- Reconnection strategy.

Measure representative performance where tooling allows.

Record actual environment and test parameters.

Do not invent requests-per-second, latency or scaling claims.

Document what would need to change for larger workloads.

---

## 41. BACKEND TESTING

Create meaningful Pytest suites.

Unit tests:

- Password hashing.
- Token handling.
- Permission decisions.
- Issue state transitions.
- Business validation.
- Cache-key construction.
- AI output validation.
- Chunking.
- Retrieval metadata.
- Job retry decisions.
- Webhook signature validation.
- Notification generation.

Integration tests:

- Authentication APIs.
- Refresh-token rotation.
- Workspace CRUD.
- Invitations.
- Workspace isolation.
- Project CRUD.
- Issue CRUD.
- Kanban ordering.
- Sprint completion.
- Message persistence.
- Notification persistence.
- GitHub synchronization fixtures.
- AI job lifecycle.
- Repository indexing.
- Vector retrieval where available.
- Database migration behavior.

Security tests:

- Unauthorized resource access.
- Cross-tenant access.
- Invalid JWTs.
- Role escalation.
- CSRF where relevant.
- Rate-limit behavior.
- Injection-resistant validation.
- Webhook replay handling.
- Unauthorized WebSocket subscriptions.
- AI retrieval isolation.

Use isolated test data.

Use real PostgreSQL for PostgreSQL-specific behavior where possible.

Mock external paid services.

Use deterministic test fixtures.

Test negative cases and failure paths, not only successful CRUD.

Aim for high coverage of critical business and security logic.

Use an initial backend line-coverage target of approximately 80% where practical, but do not inflate coverage through meaningless tests.

Report actual coverage and critical uncovered paths.

---

## 42. FRONTEND TESTING

Implement Vitest and React Testing Library tests.

Cover:

- Authentication forms.
- Form validation.
- Protected routing.
- Workspace switching.
- Project list.
- Issue creation.
- Issue editing.
- Kanban optimistic updates.
- Rollback behavior.
- Error states.
- Empty states.
- Search behavior.
- Theme switching.
- Permission-sensitive controls.
- AI review status.
- Notification count.
- WebSocket reconnect behavior where practical.
- Accessible dialog interactions.

Mock API responses using appropriate test infrastructure.

Avoid tests that only verify implementation details.

Prefer testing user-observable behavior.

---

## 43. END-TO-END TESTING

Use Playwright.

Create reproducible E2E scenarios for:

Scenario A — Authentication:
- Register a user.
- Verify applicable development-mode workflow.
- Log in.
- Access protected application pages.
- Log out.
- Confirm protected routes are inaccessible.

Scenario B — Workspace:
- Create a workspace.
- Invite another member using supported test fixtures.
- Accept invitation.
- Verify role permissions.
- Verify unauthorized workspace access is rejected.

Scenario C — Project management:
- Create project.
- Create issue.
- Assign issue.
- Add comment.
- Move issue across Kanban columns.
- Refresh page.
- Verify persistence.

Scenario D — Sprint:
- Create sprint.
- Add issues.
- Start sprint.
- Complete eligible issues.
- Complete sprint.
- Verify incomplete issue handling.

Scenario E — AI review:
- Submit source code.
- Track background job.
- Receive structured review results.
- Resolve a finding.
- Verify historical review.

Use deterministic AI fixtures.

Scenario F — Collaboration:
- Open two authorized user sessions.
- Send message.
- Verify real-time receipt.
- Disconnect and reconnect.
- Verify persisted message history.

Scenario G — Repository intelligence:
- Connect a synthetic test repository.
- Synchronize repository data.
- Index supported source files.
- Search code.
- Ask a grounded question.
- Verify source references and tenant isolation.

Scenario H — Responsive experience:
- Verify core workflows on desktop and mobile.
- Verify navigation.
- Verify no critical horizontal overflow.
- Verify accessible keyboard actions.

Scenario I — Failure recovery:
- Simulate failed API request.
- Verify clear error message.
- Verify safe retry.
- Verify no duplicate records.

Capture screenshots and traces on failure where supported.

Do not claim browser tests passed unless executed successfully.

Document browser installation blockers.

---

## 44. MANUAL QA AND ACCEPTANCE TESTING

Create a QA test matrix.

Columns:

- Test case ID.
- Feature.
- Preconditions.
- Test steps.
- Expected result.
- Actual result.
- Status.
- Evidence.
- Defect reference.

Include:

- Smoke testing.
- Functional testing.
- Regression testing.
- Integration testing.
- Negative testing.
- Boundary testing.
- Authorization testing.
- Responsive testing.
- Accessibility testing.
- Usability testing.
- Recovery testing.

Create a defect log.

For each defect:

- Description.
- Reproduction steps.
- Expected behavior.
- Actual behavior.
- Severity.
- Root cause.
- Fix.
- Regression test.

This documentation should be useful for the repository owner's QA and SDET interview preparation.

---

## 45. DOCKER AND LOCAL DEVELOPMENT

Create a reproducible Docker Compose environment.

Core services:

- frontend.
- backend.
- postgres.
- redis.
- rabbitmq.
- worker.

Optional profiles:

- Monitoring.
- Additional development tools.
- Scheduler where justified.

Use:

- Multi-stage Docker builds where beneficial.
- Appropriate base images.
- Non-root containers where practical.
- Health checks.
- Named volumes.
- Explicit service dependencies.
- Environment variables.
- Internal networking.
- Resource considerations.
- Development and production distinctions.

Avoid exposing database and broker ports unnecessarily.

Do not store secrets in image layers.

Configure .dockerignore.

Create database migration procedures.

The desired local startup workflow is:

    docker compose up --build

If environment configuration is required:

    copy .env.example .env

Then run the documented startup and migration commands.

Provide Windows PowerShell and Linux instructions.

The owner's Windows laptop has approximately 16 GB RAM and an Intel i7 processor.

Keep the default development stack reasonably lightweight.

Do not require Kubernetes or heavy local AI models.

Use optional monitoring profiles so Prometheus and Grafana are not mandatory for every development session.

Explain how to start, stop, inspect and troubleshoot containers.

Include safe guidance for managing Docker storage without deleting valuable database volumes accidentally.

---

## 46. DEVELOPMENT SCRIPTS AND REPRODUCIBILITY

Provide scripts or documented commands for:

- Initial setup.
- Backend dependency installation.
- Frontend dependency installation.
- Environment configuration.
- Database migration.
- Development server startup.
- Database seeding.
- Unit tests.
- Integration tests.
- Frontend tests.
- E2E tests.
- Linting.
- Type checking.
- Production build.
- Health checks.
- Local shutdown.

Support Windows-friendly commands or PowerShell scripts where practical.

Avoid unnecessary platform-specific assumptions.

Create a reproducible demo seed.

Seed data should include:

- Synthetic developer accounts.
- Demonstration workspace.
- Projects.
- Issues across statuses.
- Sprint history.
- Messages.
- Notifications.
- Synthetic repository data.
- Example code reviews.
- Knowledge documents.

Seed operations must be idempotent where practical.

Never seed predictable demo credentials into production automatically.

Separate demo and production configuration.

---

## 47. GITHUB ACTIONS CI/CD

Create automated CI workflows.

Backend pipeline:

- Set up Python.
- Install locked dependencies.
- Ruff check.
- Formatting check.
- Type checking.
- Unit tests.
- Integration tests with service containers.
- Coverage reporting.
- Migration verification.

Frontend pipeline:

- Set up supported Node.js.
- Install locked dependencies.
- ESLint.
- Formatting check.
- Type checking.
- Vitest.
- Production build.

E2E pipeline:

- Start required test services.
- Apply migrations.
- Seed test data.
- Start application.
- Run Playwright.
- Upload failure artifacts where appropriate.

Security pipeline:

- Dependency vulnerability checks.
- Secret scanning.
- Static analysis where practical.
- Container scanning where practical.

Use least-privilege workflow permissions.

Do not expose secrets to untrusted fork pull requests.

Avoid unsafe pull_request_target patterns.

Pin action versions appropriately and use immutable references where practical.

Configure CI on relevant pushes and pull requests.

Avoid expensive unnecessary duplicate workflows.

Do not deploy automatically to paid infrastructure.

A passing CI pipeline must reflect actual checks.

Document any checks that could not be executed in the cloud environment.

---

## 48. PRODUCTION DEPLOYMENT PREPARATION

Prepare deployment instructions, but do not purchase or provision infrastructure.

Provide:

- Production environment configuration.
- HTTPS/TLS requirements.
- Reverse proxy configuration.
- Database migration procedures.
- Secret management.
- Backup strategy.
- Restore procedures.
- Logging.
- Health checks.
- Worker scaling.
- Static frontend serving.
- WebSocket proxy configuration.
- CORS configuration.
- Resource requirements.
- Rollback considerations.

Describe a simple deployment model using a VM or managed container service.

Include an optional AWS architecture explanation covering:

- Application hosting.
- Managed PostgreSQL.
- Redis.
- Message broker options.
- Object storage if necessary.
- Networking.
- IAM.
- Monitoring.
- Cost considerations.

Do not claim deployment occurred if it did not.

Do not add Terraform or Kubernetes solely for keywords.

If core functionality is complete and resources allow, provide optional infrastructure examples with clear scope and limitations.

---

## 49. TECHNICAL DOCUMENTATION

Create complete, accurate documentation.

README.md must contain:

- Product name.
- Product overview.
- Key features.
- Technology stack.
- Architecture overview.
- Screenshots if actually captured.
- Prerequisites.
- Quick-start instructions.
- Environment variables.
- Development workflow.
- Demo-mode explanation.
- Testing commands.
- Deployment guidance.
- Known limitations.
- Security reporting information.
- Learning documentation links.
- Contribution instructions.
- Honest AI-assisted development disclosure.

Create:

- docs/architecture/SYSTEM_ARCHITECTURE.md
- docs/architecture/DATABASE_DESIGN.md
- docs/architecture/REQUEST_LIFECYCLE.md
- docs/architecture/AUTHENTICATION_FLOW.md
- docs/architecture/BACKGROUND_PROCESSING.md
- docs/architecture/REALTIME_ARCHITECTURE.md
- docs/architecture/AI_AND_RAG_ARCHITECTURE.md
- docs/api/API_REFERENCE.md
- docs/security/THREAT_MODEL.md
- docs/security/PERMISSION_MATRIX.md
- docs/security/SECURITY_REVIEW.md
- docs/testing/TEST_STRATEGY.md
- docs/testing/TEST_MATRIX.md
- docs/testing/TEST_RESULTS.md
- docs/deployment/LOCAL_SETUP_WINDOWS.md
- docs/deployment/LOCAL_SETUP_LINUX.md
- docs/deployment/PRODUCTION_DEPLOYMENT.md
- docs/deployment/TROUBLESHOOTING.md
- docs/deployment/BACKUP_AND_RECOVERY.md

Use Mermaid diagrams where helpful.

Keep documentation synchronized with implementation.

Do not document non-existent functionality as implemented.

---

## 50. LEARNING-FIRST ENGINEERING DOCUMENTATION

This requirement is essential.

The repository owner is an early-career engineer developing Python, full-stack, AI, testing and DevOps skills.

Assume the learner understands some basic programming concepts but needs clear explanations of real-world system development.

Create a structured learning handbook.

Suggested files:

    docs/learning/
      00_START_HERE.md
      01_PYTHON_FUNDAMENTALS.md
      02_OBJECT_ORIENTED_PROGRAMMING.md
      03_PYTHON_TYPE_HINTS.md
      04_ASYNC_AWAIT.md
      05_FASTAPI_EXPLAINED.md
      06_API_REQUEST_LIFECYCLE.md
      07_PYDANTIC_VALIDATION.md
      08_SQLALCHEMY_ORM.md
      09_SQL_AND_POSTGRESQL.md
      10_ALEMBIC_MIGRATIONS.md
      11_AUTHENTICATION_AND_JWT.md
      12_AUTHORIZATION_AND_RBAC.md
      13_MULTI_TENANCY.md
      14_REDIS_CACHING.md
      15_RABBITMQ_AND_CELERY.md
      16_WEBSOCKETS.md
      17_REACT_FUNDAMENTALS.md
      18_TYPESCRIPT_FUNDAMENTALS.md
      19_REACT_HOOKS_AND_STATE.md
      20_FRONTEND_API_INTEGRATION.md
      21_LLM_INTEGRATION.md
      22_EMBEDDINGS_AND_VECTOR_SEARCH.md
      23_RAG_EXPLAINED.md
      24_AI_AGENTS_AND_TOOLS.md
      25_PYTEST_AND_MOCKING.md
      26_PLAYWRIGHT_TESTING.md
      27_DOCKER_EXPLAINED.md
      28_CI_CD_EXPLAINED.md
      29_LINUX_AND_NETWORKING.md
      30_MONITORING_AND_SRE.md
      31_SYSTEM_DESIGN.md
      32_APPLICATION_SECURITY.md
      33_DEBUGGING_GUIDE.md
      34_DESIGN_PATTERNS.md
      35_DSA_IN_REAL_APPLICATIONS.md
      36_COMPLETE_CODE_WALKTHROUGH.md
      37_HANDS_ON_EXERCISES.md
      38_LEARNING_ROADMAP.md

For each major concept, explain:

1. What the technology or concept is.
2. Why the application needs it.
3. Where it exists in the actual repository.
4. Which files to read first.
5. Which classes, functions or components implement it.
6. How data flows through it.
7. A simple beginner-friendly example.
8. A realistic application example.
9. Common mistakes.
10. Relevant edge cases.
11. How to debug it.
12. Security implications.
13. Performance implications.
14. Alternatives.
15. Trade-offs.
16. Interview questions.
17. Practice exercises.

Use actual repository paths and symbols.

Do not invent file names or functions.

For complex functions, provide step-by-step walkthroughs in documentation.

Include diagrams and small dry runs.

Explain programming fundamentals before advanced abstractions.

Teach:

- Variables and data types.
- Functions.
- Lists, dictionaries and sets.
- Exceptions.
- Classes and objects.
- Inheritance and composition.
- Generators where used.
- Context managers.
- Decorators where used.
- Async programming.
- HTTP.
- JSON.
- APIs.
- SQL.
- Transactions.
- Indexes.
- Networking.
- Process and thread concepts.
- Background workers.
- Caching.
- Distributed-system failure modes.

Show where each concept appears in this application.

---

## 51. INTERVIEW PREPARATION SYSTEM

Create a dedicated interview preparation handbook grounded in the actual codebase.

Suggested structure:

    docs/interview/
      00_PROJECT_PITCH.md
      01_PYTHON_INTERVIEW.md
      02_BACKEND_INTERVIEW.md
      03_FASTAPI_INTERVIEW.md
      04_SQL_DATABASE_INTERVIEW.md
      05_REACT_TYPESCRIPT_INTERVIEW.md
      06_FULL_STACK_INTERVIEW.md
      07_AI_LLM_RAG_INTERVIEW.md
      08_QA_SDET_INTERVIEW.md
      09_DEVOPS_SRE_INTERVIEW.md
      10_SYSTEM_DESIGN_INTERVIEW.md
      11_SECURITY_INTERVIEW.md
      12_SCENARIO_BASED_QUESTIONS.md
      13_DSA_AND_CODING_EXERCISES.md
      14_LIVE_CODING_MODIFICATIONS.md
      15_MOCK_INTERVIEWS.md
      16_RESUME_PROJECT_GUIDANCE.md
      17_ARCHITECTURE_PRESENTATION.md

Prepare approximately 150 or more meaningful questions if execution resources allow.

Prioritize quality and project relevance over question count.

Each important question should include:

- Question.
- Beginner-friendly explanation.
- Concise interview-ready answer.
- Deeper technical answer.
- Relevant repository files.
- Possible follow-up questions.
- Common incorrect answers.
- Practical verification exercise where appropriate.

Include questions such as:

- Why FastAPI instead of Django?
- Why use PostgreSQL?
- Why use SQLAlchemy?
- What is a database transaction?
- What happens when two users edit the same issue?
- What is optimistic concurrency?
- Why do we need database indexes?
- What is the N+1 query problem?
- What is asynchronous programming?
- What happens if a blocking function runs inside an async endpoint?
- How does JWT authentication work?
- Why do we rotate refresh tokens?
- How do we revoke sessions?
- What is the difference between authentication and authorization?
- How do we prevent cross-tenant data access?
- Why use Redis?
- How is cache invalidation performed?
- What happens when Redis is unavailable?
- Why use RabbitMQ?
- Why use Celery?
- What happens when a worker crashes?
- What is idempotency?
- What is at-least-once message delivery?
- Why use WebSockets?
- How is WebSocket authorization enforced?
- What happens when a user disconnects?
- How does RAG work?
- What are embeddings?
- What is vector similarity?
- How do we prevent prompt injection?
- How do we prevent private code leakage?
- How do we validate AI output?
- How do we test nondeterministic systems?
- Why use React Query?
- What is optimistic UI?
- How do we handle failed optimistic updates?
- What is the purpose of Docker?
- What is the difference between an image and a container?
- How do CI pipelines work?
- What is readiness versus liveness?
- What are logs, metrics and traces?
- How would we scale this application?
- Why did we choose a modular monolith?
- When would microservices become appropriate?
- How would we diagnose slow API responses?
- How would we recover failed background jobs?
- How do we test authorization?
- How would we deploy the application securely?

Prepare different project explanations:

- 30-second overview.
- 60-second recruiter explanation.
- 2-minute technical interview explanation.
- 5-minute architecture walkthrough.
- Detailed system-design discussion.

Do not fabricate personal experiences or claim the owner independently implemented functionality they have not yet studied or modified.

Provide honest resume examples based on verified project features.

---

## 52. HANDS-ON LEARNING EXERCISES

Create practical exercises that the owner can perform after cloning the project.

Beginner:

- Add a new API endpoint.
- Add a new Pydantic field.
- Add a simple React component.
- Add form validation.
- Write a SQL SELECT query.
- Write a unit test.
- Debug an incorrect API response.

Intermediate:

- Add an issue filter.
- Add a new notification preference.
- Create a database migration.
- Implement a cache invalidation rule.
- Add a new workspace permission.
- Add a background task.
- Add a Playwright test.
- Add a dashboard metric.

Advanced:

- Fix a concurrency issue.
- Optimize an inefficient database query.
- Add a new AI provider.
- Improve retrieval ranking.
- Add a secure assistant tool.
- Improve worker retry behavior.
- Investigate a simulated production incident.
- Add observability metrics.
- Implement a controlled deployment change.

For each exercise provide:

- Objective.
- Difficulty.
- Relevant files.
- Expected behavior.
- Hints.
- Acceptance criteria.
- Suggested tests.
- Optional solution reference.

Provide exercises without immediately revealing the full solution.

Include intentional debugging exercises in isolated teaching examples, never by deliberately introducing defects into the actual application.

---

## 53. ALGORITHMS AND DATA STRUCTURES IN THE APPLICATION

Explain real DSA concepts used by the project.

Examples:

- Lists for ordered data.
- Dictionaries for lookup.
- Sets for uniqueness.
- Hash maps for efficient grouping.
- Queues for asynchronous work.
- Sorting for issue ordering.
- Graphs for dependency relationships.
- Cycle detection for task dependencies.
- Search and filtering.
- Pagination.
- String processing for repository indexing.
- Similarity calculations for vector retrieval.
- Time and space complexity.

For each relevant algorithm:

- Explain the problem.
- Explain the naive approach.
- Explain the implemented approach.
- Provide a small dry run.
- Describe time complexity.
- Describe space complexity.
- Identify edge cases.
- Provide a practice problem.

Do not force algorithms into business logic unnecessarily.

Use standard library and framework functionality where appropriate.

Teach why the chosen solution is practical.

---

## 54. PRODUCT DEMONSTRATION EXPERIENCE

Create a polished demonstration environment.

Provide clearly labeled synthetic data.

A recruiter or developer should be able to follow a coherent demonstration:

1. Sign in using a documented demo account.
2. Open the engineering dashboard.
3. Create or open a project.
4. Create an issue.
5. Assign the issue.
6. Move the issue across the Kanban board.
7. Open a repository demonstration.
8. Submit code for AI review.
9. Inspect review findings.
10. Search repository knowledge.
11. Send a collaboration message.
12. View notifications.
13. Inspect analytics.
14. Explore system architecture documentation.

Demo mode must visibly identify synthetic repository data and mock AI responses.

Do not simulate success while leaving the underlying workflow nonfunctional.

Create a short product demonstration script.

Capture screenshots of actual running pages if browser tooling permits.

Do not create fake screenshots.

---

## 55. IMPLEMENTATION MILESTONES AND PRIORITIES

Execute the following milestones in dependency order.

Priority P0 — Working core application:

Milestone 1:
Environment preflight, repository initialization, AGENTS.md, concise requirements, monorepo structure and dependency setup.

Milestone 2:
FastAPI foundation, configuration, database connection, initial migrations, error handling, health checks and testing foundation.

Milestone 3:
Authentication, secure sessions, user profiles and relevant backend/frontend tests.

Milestone 4:
Workspace management, RBAC, tenant isolation, workspace switching and negative authorization tests.

Milestone 5:
Responsive application shell, navigation, themes, typed API client, form components and frontend foundations.

Milestone 6:
Projects, issues, task comments, assignments and end-to-end persistence.

Milestone 7:
Kanban, backlog, filtering, sprint management and actual dashboard data.

Milestone 8:
Redis, RabbitMQ, Celery, durable job state and failure handling.

Milestone 9:
AI provider abstraction, deterministic demo mode and complete asynchronous AI code review workflow.

Milestone 10:
Core Docker configuration, CI, README and working local startup instructions.

Priority P1 — Professional collaboration and intelligence:

Milestone 11:
Real-time messaging, presence and WebSocket authorization.

Milestone 12:
Notifications and activity history.

Milestone 13:
GitHub integration and synthetic test fixtures.

Milestone 14:
Repository indexing and search.

Milestone 15:
Embeddings, pgvector and RAG with source references.

Milestone 16:
AI developer assistant and knowledge base.

Milestone 17:
Global search, command palette and analytics.

Milestone 18:
Premium visual refinement, responsive design and accessibility.

Priority P2 — Advanced engineering:

Milestone 19:
Controlled AI tools and agent workflows.

Milestone 20:
Advanced reliability, job reconciliation and operational diagnostics.

Milestone 21:
Prometheus, Grafana and sample alerting.

Milestone 22:
Performance optimization and expanded security validation.

Milestone 23:
Expanded automated testing, E2E regression and defect remediation.

Milestone 24:
Production deployment preparation and detailed learning documentation.

Milestone 25:
Interview handbook, code walkthroughs, exercises, resume guidance and final demonstration.

Start useful learning notes during each milestone rather than deferring all documentation to the end.

Complete the highest-value functional workflows first.

Do not sacrifice P0 stability to implement partially functional P2 features.

If sufficient resources remain, continue expanding and refining the application.

---

## 56. QUALITY GATES AFTER EVERY MILESTONE

Before marking a milestone complete:

1. Review the implementation.
2. Verify business requirements.
3. Verify input validation.
4. Verify authorization.
5. Review database consistency.
6. Review concurrency and failure behavior.
7. Run relevant backend tests.
8. Run relevant frontend tests.
9. Run relevant lint checks.
10. Run relevant type checks.
11. Review frontend loading and error states.
12. Check for secrets.
13. Update documentation.
14. Create a meaningful Git commit.
15. Push the checkpoint where supported.
16. Update the feature matrix.
17. Continue to the next milestone.

If a test fails:

- Investigate the failure.
- Identify the root cause.
- Correct the implementation or genuinely incorrect test expectation.
- Add regression coverage where appropriate.
- Rerun the test.

Do not delete important assertions merely to achieve passing tests.

Do not hide failures.

If a milestone cannot be completely verified due to environment restrictions, mark it PARTIALLY_VERIFIED or BLOCKED and record the evidence.

---

## 57. FINAL VERIFICATION AND RELEASE GATE

Before final delivery, perform a comprehensive audit.

Repository:

- No accidental secrets.
- No unnecessary generated dependencies.
- No dead placeholder files.
- No misleading README claims.
- Valid dependency specifications.
- Meaningful Git history.

Backend:

- Application imports successfully.
- Backend starts where supported.
- Configuration validation works.
- Database migrations work.
- Core APIs function.
- Error handling is consistent.
- Authentication works.
- Authorization works.
- Tenant isolation is verified.
- Background processing is reliable within tested conditions.

Frontend:

- TypeScript checks pass.
- Production build succeeds.
- Navigation works.
- Core forms work.
- API integration works.
- Loading and error states exist.
- Themes work.
- Responsive layouts are usable.
- No critical browser console errors in verified flows.

AI:

- Provider abstraction works.
- Demo provider is explicitly labeled.
- Structured outputs are validated.
- AI job lifecycle is tested.
- Retrieval is tenant-scoped.
- Source citations are accurate where supported.
- External credential requirements are documented.

Infrastructure:

- Dockerfiles are valid.
- Compose configuration is validated where supported.
- CI workflows are valid.
- Health checks are documented.
- Startup instructions are reproducible.

Testing:

- Run available unit tests.
- Run available integration tests.
- Run available frontend tests.
- Run available E2E tests.
- Record actual pass/fail counts.
- Record actual coverage.
- Record skipped tests and reasons.

Security:

- Review authorization.
- Review secret handling.
- Review unsafe input handling.
- Review AI data boundaries.
- Review dependency findings.
- Review security configuration.

Documentation:

- Setup instructions match actual code.
- Architecture diagrams match implementation.
- Learning files reference real symbols.
- Interview answers match actual decisions.
- Known limitations are accurate.

Do not claim a production-ready release if important acceptance criteria remain unverified.

Classify final readiness honestly:

- Verified local demonstration.
- Verified development release.
- Deployment candidate.
- Production-ready only if genuinely justified.

---

## 58. FINAL REPORT

Create docs/FINAL_REPORT.md.

Include:

1. Executive summary.
2. Product overview.
3. Implemented features.
4. Feature status matrix.
5. Final architecture.
6. Database design.
7. Technology choices.
8. Important architectural decisions.
9. Actual source-code structure.
10. Git commits.
11. Remote push status.
12. Pull request URL if available.
13. Backend test results.
14. Frontend test results.
15. E2E results.
16. Build results.
17. Security findings.
18. Performance observations.
19. Screenshots of actual application where available.
20. External services required.
21. Demo-mode limitations.
22. Known defects.
23. Unverified functionality.
24. Remaining work.
25. Exact local setup instructions.
26. Recommended learning order.
27. Most important interview topics.
28. Exact continuation instructions.

Include an explicit section named:

WHAT THE OWNER MUST DO AFTER RETURNING

Explain:

- Which GitHub branch or pull request to review.
- How to inspect commit history.
- How to clone the repository.
- Which software must be installed locally.
- How to configure environment variables.
- How to start the application.
- How to access the frontend and backend.
- How to use demo mode.
- How to configure real AI.
- How to configure GitHub integration.
- How to run all tests.
- Which files to study first.

Do not fabricate successful verification.

---

## 59. RESUME WORK AND CONTINUATION PROTOCOL

Maintain docs/RESUME_WORK.md throughout development.

If the task stops before everything is complete, the next coding session must be able to continue without redoing the project.

Record:

- Latest stable milestone.
- Current branch.
- Last local commit.
- Last successfully pushed commit.
- Working features.
- Incomplete features.
- Known failing tests.
- Environment configuration.
- Required services.
- Next exact commands.
- Next implementation files.
- Prioritized remaining tasks.

Include a short continuation prompt instructing the next coding session to inspect:

- AGENTS.md
- docs/DEVELOPMENT_PROGRESS.md
- docs/FEATURE_MATRIX.md
- docs/KNOWN_ISSUES.md
- docs/RESUME_WORK.md
- Current Git status and history

The continuation process must preserve completed work.

Do not unnecessarily reinitialize the repository.

---

## 60. FINAL EXECUTION DIRECTIVE

Begin now.

First inspect the cloud environment and repository.

Then establish the initial development checkpoint and proceed into implementation.

Do not return only an architecture proposal, requirements document or task list.

Build the actual application.

Keep the frontend and backend equally important.

Complete vertical workflows.

Implement real functionality.

Write readable, maintainable source code.

Test important business logic and failure paths.

Preserve meaningful Git history.

Push verified development checkpoints using authorized capabilities.

Keep the public repository free of secrets.

Provide learning-oriented comments and detailed implementation-specific documentation.

Use sensible engineering judgment.

When a nonessential capability is blocked, document the blocker and continue with independent features.

When a fundamental capability is unavailable, preserve progress and explain the exact requirement for resumption.

Use the maximum useful available execution resources without wasting allowance on unnecessary complexity or repeated operations.

The owner expects a serious software engineering project that can be run locally, demonstrated to recruiters, studied for interviews and maintained over time.

Deliver the strongest stable and genuinely verified version of DevCollab AI possible within the available execution environment.

START IMPLEMENTATION NOW.
