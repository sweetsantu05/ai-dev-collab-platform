import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useQueries } from "@tanstack/react-query";
import { Activity, AlarmClock, ArrowRight, ArrowUpRight, Bot, Boxes, Check, CheckCircle2, CircleDot, FolderGit2, GitPullRequest, ListTodo, Plus, Sparkles, Users } from "lucide-react";
import { request } from "./api";
import { ErrorNotice, Loading } from "./ui";
import { base, type Context, useRead } from "./workspaceData";
import { onboardingKey, readOnboardingState, writeOnboardingState, type OnboardingState } from "./onboardingState";
import "./styles/dashboard.css";

interface Issue { id: string; identifier: string; title: string; status: string; priority: string; due_date: string | null; project_id: string }
interface ActivityItem { id: number; project_id: string; summary: string; created_at: string }
interface ProjectProgress { id: string; name: string; key: string; issue_count: number; completed_count: number }
interface ActiveSprint { id: string; project_id: string; project_name: string; project_key: string; name: string; goal: string; start_date: string; end_date: string }
interface DashboardData { active_projects: number; open_issues: number; completed_issues: number; overdue_issues: number; assigned_to_me: number; status_counts: Record<string, number>; recent_activity: ActivityItem[]; upcoming_deadlines: Issue[]; assigned_issues: Issue[]; project_progress: ProjectProgress[]; active_sprints: ActiveSprint[] }
interface Review { id: string; language: string; provider: string; status: string; created_at: string }
interface Repository { id: string; slug: string; mode: string; indexed_chunks?: number; sync_required?: boolean }
interface SprintProgress { issues: number; completed: number; estimate: number; completed_estimate: number }
interface Inbox { unread: number; items: { id: number; seen: boolean; summary: string }[] }
const readable = (value: string) => value.replaceAll("_", " ");
const dateLabel = (value: string) => new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" }).format(new Date(value + "T12:00:00"));
const dateTimeLabel = (value: string) => new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }).format(new Date(value));

function useSetupState(workspaceId: string, userId: string) {
  const key = onboardingKey(workspaceId, userId);
  const [state, setState] = useState(() => readOnboardingState(key));
  const update = (changes: Partial<OnboardingState>) => setState((current) => {
    const next = { ...current, ...changes };
    writeOnboardingState(key, next);
    return next;
  });
  return { state, update };
}

export function Dashboard({ workspace, session }: Context) {
  const path = base(workspace);
  const dashboard = useRead<DashboardData>(path + "/dashboard", session);
  const reviews = useRead<Review[]>(path + "/intel/reviews", session);
  const repositories = useRead<Repository[]>(path + "/github", session);
  const inbox = useRead<Inbox>(path + "/notifications", session);
  const { state: setupState, update: updateSetup } = useSetupState(workspace.id, session.user.id);
  const sprintProgress = useQueries({ queries: (dashboard.data?.active_sprints ?? []).map((sprint) => {
    const sprintPath = path + "/projects/" + sprint.project_id + "/sprints/" + sprint.id + "/progress";
    return { queryKey: [session.user.id, sprintPath], queryFn: ({ signal }: { signal: AbortSignal }) => request<SprintProgress>(sprintPath, { signal }, session.access_token) };
  }) });
  if (dashboard.isPending) return <Loading />;
  if (dashboard.error) return <ErrorNotice error={dashboard.error} retry={dashboard.refetch} />;
  const data = dashboard.data;
  const projectById = new Map(data.project_progress.map((project) => [project.id, project]));
  const totalIssues = Object.values(data.status_counts).reduce((total, count) => total + count, 0);
  const repoRows = repositories.data ?? [];
  const reviewRows = reviews.data ?? [];
  const steps = [
    { label: "Create a project", done: data.project_progress.length > 0 },
    { label: "Add your first issue", done: totalIssues > 0 },
    { label: "Invite a teammate", done: setupState.invitationSent },
    { label: "Connect a repository", done: repoRows.length > 0 },
    { label: "Explore the AI studio", done: setupState.exploredAi || reviewRows.length > 0 },
  ];
  const completedSteps = steps.filter((step) => step.done).length;
  const needsSetup = completedSteps < steps.length;
  const showSetup = needsSetup && !setupState.dismissed;
  const firstName = session.user.name.trim().split(/\s+/)[0] || "there";

  return <section className="dashboard-page">
    <header className="dashboard-hero">
      <div><span className="eyebrow">{workspace.name} · workspace overview</span><h1>Good to see you, {firstName}</h1><p>Here’s what’s moving across your team, and what needs your attention.</p></div>
      <div className="dashboard-actions"><Link className="dashboard-secondary-action" to="/intelligence"><Sparkles size={16}/>AI studio</Link>{workspace.role === "viewer" ? <Link className="primary" to="/projects"><Boxes size={16}/>Open projects</Link> : <Link className="primary" to="/projects?create=1"><Plus size={16}/>New project</Link>}</div>
    </header>

    {needsSetup && <section className={"setup-card panel " + (showSetup ? "" : "setup-card-compact")} aria-labelledby="setup-title">
      {showSetup ? <>
        <div className="setup-card-heading"><div className="setup-icon"><Sparkles size={19}/></div><div><span className="eyebrow">A few steps to get started</span><h2 id="setup-title">Make this workspace yours</h2><p>Your progress saves in this browser. Pause and pick it up later.</p></div><span className="setup-count">{completedSteps} of {steps.length}</span></div>
        <ol className="setup-checklist">{steps.map((step, index) => <li className={step.done ? "complete" : ""} key={step.label}><span className="setup-step-icon" aria-hidden="true">{step.done ? <Check size={15}/> : index + 1}</span><span>{step.label}</span>{step.done && <span className="setup-done">Done</span>}</li>)}</ol>
        <div className="setup-card-footer"><Link className="primary" to="/onboarding">Continue setup <ArrowRight size={15}/></Link><button className="text-action" onClick={() => updateSetup({ dismissed: true })}>Skip for now</button></div>
      </> : <div className="setup-resume"><div><span className="eyebrow">Getting started · {completedSteps}/{steps.length}</span><h2 id="setup-title">Your setup is ready when you are</h2></div><Link className="dashboard-secondary-action" to="/onboarding">Resume setup <ArrowRight size={15}/></Link></div>}
    </section>}

    <section className="dashboard-stats" aria-label="Workspace at a glance">
      <Metric label="Active projects" value={data.active_projects} icon={<Boxes size={18}/>} detail="In this workspace"/>
      <Metric label="Open issues" value={data.open_issues} icon={<CircleDot size={18}/>} detail="Across active projects"/>
      <Metric label="Assigned to you" value={data.assigned_to_me} icon={<ListTodo size={18}/>} detail="Still in progress" href="/my-work"/>
      <Metric label="Overdue" value={data.overdue_issues} icon={<AlarmClock size={18}/>} detail="Open past their due date" tone={data.overdue_issues ? "warning" : "quiet"}/>
    </section>

    <div className="dashboard-columns"><div className="dashboard-primary-column">
      <section className="dashboard-panel" aria-labelledby="projects-title"><PanelHeading eyebrow="Delivery" title="Project progress" id="projects-title" link="/projects" linkText="All projects"/>
        {data.project_progress.length ? <div className="project-progress-list">{data.project_progress.map((project) => {
          const percent = project.issue_count ? Math.round(project.completed_count / project.issue_count * 100) : 0;
          return <Link className="project-progress-item" key={project.id} to={"/projects/" + project.id}><span className="project-monogram"><FolderGit2 size={17}/></span><span className="project-progress-main"><span className="project-progress-title"><b>{project.name}</b><small>{project.key}</small></span><span className="progress-track"><span style={{ width: percent + "%" }}/></span></span><span className="project-progress-count">{project.issue_count ? project.completed_count + "/" + project.issue_count + " done" : "No issues yet"}</span></Link>;
        })}</div> : <EmptyState icon={<Boxes size={19}/>} title="Your first project starts here" detail="Create a project to bring issues, plans and team activity together." link="/projects" action="Explore projects"/>}
      </section>

      <section className="dashboard-panel" aria-labelledby="assigned-title"><div className="dashboard-panel-heading"><div><span className="eyebrow">Personal focus</span><h2 id="assigned-title">Assigned to you</h2></div><span className="dashboard-number">{data.assigned_to_me}</span></div>
        {data.assigned_issues.length ? <ul className="dashboard-issue-list">{data.assigned_issues.map((issue) => {
          const project = projectById.get(issue.project_id);
          return <li key={issue.id}><Link to={"/projects/" + issue.project_id + "?tab=Issues&issue=" + issue.id}><span className="issue-id">{issue.identifier}</span><b>{issue.title}</b><span className={"status-dot status-" + issue.status} aria-hidden="true"/><span className="issue-status">{readable(issue.status)}</span>{issue.due_date && <time dateTime={issue.due_date}>Due {dateLabel(issue.due_date)}</time>}{project && <small className="issue-project">{project.name}</small>}</Link></li>;
        })}</ul> : <EmptyState icon={<CheckCircle2 size={19}/>} title="Nothing assigned right now" detail={totalIssues ? "You’re clear. Check project boards for the next task." : "When a teammate assigns work to you, it will appear here."} link="/projects" action="View project boards"/>}
      </section>

      <section className="dashboard-panel" aria-labelledby="activity-title"><PanelHeading eyebrow="Across your workspace" title="Recent activity" id="activity-title" link="/collaboration" linkText="Open activity"/>
        {data.recent_activity.length ? <ol className="activity-list">{data.recent_activity.slice(0, 6).map((event) => <li key={event.id}><span className="activity-marker"><Activity size={14}/></span><span className="activity-copy"><b>{event.summary}</b><small>{projectById.get(event.project_id)?.name ? projectById.get(event.project_id)!.name + " · " : ""}{dateTimeLabel(event.created_at)}</small></span></li>)}</ol> : <EmptyState icon={<Activity size={19}/>} title="Your team activity will show up here" detail="Project and issue changes appear here as your team works."/>}
      </section>
    </div><div className="dashboard-side-column">
      <section className="dashboard-panel" aria-labelledby="sprint-title"><PanelHeading eyebrow="In motion" title="Active sprints" id="sprint-title"/>
        {data.active_sprints.length ? <div className="sprint-list">{data.active_sprints.map((sprint, index) => {
          const progress = sprintProgress[index]?.data;
          const percent = progress && progress.issues ? Math.round(progress.completed / progress.issues * 100) : 0;
          return <article className="sprint-card" key={sprint.id}><div className="sprint-project">{sprint.project_key} <span>·</span> {sprint.project_name}</div><h3>{sprint.name}</h3>{sprint.goal && <p>{sprint.goal}</p>}{progress ? <><div className="sprint-progress-label"><span>{progress.completed} of {progress.issues} issues</span><b>{percent}%</b></div><progress value={percent} max={100} aria-label={sprint.name + " completion " + percent + "%"}/></> : sprintProgress[index]?.error ? <ErrorNotice error={sprintProgress[index].error}/> : <Loading/>}<small>Ends {dateLabel(sprint.end_date)}</small></article>;
        })}</div> : <EmptyState icon={<CheckCircle2 size={19}/>} title="No active sprint" detail="Start a sprint from a project board to track the team’s current goal." link="/projects" action="Browse projects"/>}
      </section>

      <section className="dashboard-panel" aria-labelledby="deadline-title"><PanelHeading eyebrow="Plan ahead" title="Upcoming deadlines" id="deadline-title" icon={<AlarmClock size={17}/>}/>
        {data.upcoming_deadlines.length ? <ul className="deadline-list">{data.upcoming_deadlines.slice(0, 5).map((issue) => <li key={issue.id}><Link to={"/projects/" + issue.project_id + "?tab=Issues&issue=" + issue.id}><time dateTime={issue.due_date ?? undefined}>{issue.due_date ? dateLabel(issue.due_date) : ""}</time><span><b>{issue.title}</b><small>{issue.identifier}</small></span><ArrowRight size={14}/></Link></li>)}</ul> : <EmptyState icon={<AlarmClock size={19}/>} title="No upcoming deadlines" detail="Open issue due dates will appear here."/>}
      </section>

      <section className="dashboard-panel" aria-labelledby="review-title"><PanelHeading eyebrow="Intelligence" title="AI code reviews" id="review-title" icon={<GitPullRequest size={17}/>}/>
        {reviews.isPending ? <Loading/> : reviews.error ? <ErrorNotice error={reviews.error} retry={reviews.refetch}/> : reviewRows.length ? <><div className="review-summary"><span className="review-total">{reviewRows.length}</span><span><b>Recent reviews</b><small>{reviewRows.filter((review) => review.status === "queued" || review.status === "running").length} in progress</small></span></div><ul className="review-list">{reviewRows.slice(0, 3).map((review) => <li key={review.id}><span className={"review-state review-" + review.status}/><span>{review.language}</span><span className="review-status">{readable(review.status)}</span></li>)}</ul></> : <EmptyState icon={<Bot size={19}/>} title="No reviews submitted yet" detail="Use the AI studio to request a review. Demo results are deterministic." link="/intelligence" action="Open AI studio"/>}
        <Link className="dashboard-bottom-link" to="/intelligence">Review workspace <ArrowUpRight size={14}/></Link>
      </section>

      <section className="dashboard-panel" aria-labelledby="repos-title"><PanelHeading eyebrow="Source context" title="Repositories" id="repos-title" icon={<FolderGit2 size={17}/>}/>
        {repositories.isPending ? <Loading/> : repositories.error ? <ErrorNotice error={repositories.error} retry={repositories.refetch}/> : repoRows.length ? <ul className="repository-list">{repoRows.slice(0, 3).map((repo) => <li key={repo.id}><span className="repo-avatar"><FolderGit2 size={15}/></span><span><b>{repo.slug}</b><small>{repo.mode === "fixture" ? "Synthetic sample" : repo.sync_required ? "Sync recommended" : repo.indexed_chunks ? "Indexed source" : "Connected"}</small></span></li>)}</ul> : <EmptyState icon={<FolderGit2 size={19}/>} title="No repository connected" detail="Connect an approved repository or explore the clearly labeled synthetic sample." link="/repositories" action="Open repositories"/>}
        <Link className="dashboard-bottom-link" to="/repositories">Repository workspace <ArrowUpRight size={14}/></Link>
      </section>

      <section className="dashboard-panel" aria-labelledby="inbox-title"><PanelHeading eyebrow="Team pulse" title="Notifications" id="inbox-title" icon={<Users size={17}/>}/>
        {inbox.isPending ? <Loading/> : inbox.error ? <ErrorNotice error={inbox.error} retry={inbox.refetch}/> : <><div className="inbox-count">{inbox.data.unread}</div><p>unread {inbox.data.unread === 1 ? "update" : "updates"} in your workspace</p><Link className="dashboard-bottom-link" to="/collaboration">Open collaboration <ArrowUpRight size={14}/></Link></>}
      </section>
    </div></div>
  </section>;
}

function PanelHeading({ eyebrow, title, id, link, linkText, icon }: { eyebrow: string; title: string; id: string; link?: string; linkText?: string; icon?: ReactNode }) {
  return <div className="dashboard-panel-heading"><div><span className="eyebrow">{eyebrow}</span><h2 id={id}>{title}</h2></div>{link ? <Link to={link} className="dashboard-inline-link">{linkText}<ArrowUpRight size={14}/></Link> : icon && <span className="dashboard-icon-muted">{icon}</span>}</div>;
}
function Metric({ label, value, icon, detail, tone = "quiet", href }: { label: string; value: number; icon: ReactNode; detail: string; tone?: "quiet" | "warning"; href?: string }) {
  const contents = <><div className="metric-topline"><span className="metric-icon">{icon}</span>{tone === "warning" && value > 0 && <span className="metric-alert">Needs attention</span>}</div><span className="metric-label">{label}</span><strong>{value}</strong><small>{detail}</small>{href && <span className="metric-shortcut">Open my work <ArrowUpRight size={14}/></span>}</>;
  return href ? <Link className={"dashboard-metric metric-link metric-" + tone} to={href} aria-label={`${label}: ${value}. Open my work`}>{contents}</Link> : <article className={"dashboard-metric metric-" + tone}>{contents}</article>;
}
function EmptyState({ icon, title, detail, link, action }: { icon: ReactNode; title: string; detail: string; link?: string; action?: string }) {
  return <div className="dashboard-empty"><span>{icon}</span><div><b>{title}</b><p>{detail}</p>{link && action && <Link to={link} className="dashboard-inline-link">{action}<ArrowRight size={14}/></Link>}</div></div>;
}
