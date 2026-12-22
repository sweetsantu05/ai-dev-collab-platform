import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Bot, Check, Circle, FolderGit2, Layers3, Users } from "lucide-react";
import { json, request } from "./api";
import { base, type Context, type Member, useRead, useWrite } from "./workspaceData";
import { ErrorNotice, Form, field, Heading, Loading } from "./ui";
import { onboardingKey, readOnboardingState, writeOnboardingState, type OnboardingState } from "./onboardingState";
import "./styles/dashboard.css";

interface Project { id: string; name: string; key: string }
interface Repository { id: string; slug: string; mode: string }
interface Review { id: string; status: string }
interface Summary { status_counts: Record<string, number> }
const icons = [Layers3, Circle, Users, FolderGit2, Bot];

export function GuidedOnboarding({ workspace, session }: Context) {
  const path = base(workspace);
  const cache = useQueryClient();
  const navigate = useNavigate();
  const write = useWrite(session);
  const projects = useRead<Project[]>(path + "/projects", session);
  const dashboard = useRead<Summary>(path + "/dashboard", session);
  const repositories = useRead<Repository[]>(path + "/github", session);
  const reviews = useRead<Review[]>(path + "/intel/reviews", session);
  const capabilities = useRead<{ provider: string }>(path + "/intel/capabilities", session);
  const members = useRead<Member[]>(path + "/members", session);
  const storageKey = onboardingKey(workspace.id, session.user.id);
  const [state, setState] = useState(() => readOnboardingState(storageKey));
  const [repositoryError, setRepositoryError] = useState<unknown>(null);
  const [connecting, setConnecting] = useState(false);
  const update = (changes: Partial<OnboardingState>) => setState((current) => {
    const next = { ...current, ...changes };
    writeOnboardingState(storageKey, next);
    return next;
  });
  const project = projects.data?.[0];
  const issueCount = Object.values(dashboard.data?.status_counts ?? {}).reduce((sum, count) => sum + count, 0);
  const projectDone = !!projects.data?.length;
  const issueDone = issueCount > 0;
  const inviteDone = state.invitationSent;
  const repositoryDone = !!repositories.data?.length;
  const aiDone = state.exploredAi || !!reviews.data?.length;
  const steps = [projectDone, issueDone, inviteDone, repositoryDone, aiDone];
  const done = steps.filter(Boolean).length;
  const canInvite = ["owner", "admin"].includes(workspace.role);
  const roles = workspace.role === "owner" ? ["admin", "developer", "qa", "viewer"] : ["developer", "qa", "viewer"];
  const connectSample = async () => {
    setConnecting(true);
    setRepositoryError(null);
    try {
      await request(path + "/github", json("POST", { mode: "fixture", slug: "example/compass" }), session.access_token);
      await cache.invalidateQueries({ queryKey: [session.user.id, path + "/github"] });
    } catch (error) {
      setRepositoryError(error);
    } finally {
      setConnecting(false);
    }
  };
  const finish = () => {
    update({ dismissed: true });
    navigate("/overview");
  };

  if (projects.isPending || dashboard.isPending || repositories.isPending || reviews.isPending || members.isPending) return <Loading />;
  const loadError = projects.error || dashboard.error || repositories.error || reviews.error || members.error;
  if (loadError) return <ErrorNotice error={loadError} retry={() => { void Promise.all([projects.refetch(), dashboard.refetch(), repositories.refetch(), reviews.refetch(), members.refetch()]); }} />;

  return <section className="guided-onboarding">
    <Heading section={workspace.name + " · getting started"} title="Build your workspace, one step at a time" />
    <p className="guided-lede">A short path through the core workflows. Your work is saved as you go, and you can skip ahead or come back any time.</p>
    <div className="guided-progress panel"><div><span className="eyebrow">Workspace setup</span><b>{done} of 5 steps complete</b></div><progress value={done} max={5} aria-label={done + " of 5 setup steps complete"}/></div>
    <ol className="guided-steps">
      <li className={projectDone ? "guided-step is-done" : "guided-step is-current"}>
        <StepMark done={projectDone} index={0}/><div className="guided-step-content"><div className="guided-step-heading"><div><span className="eyebrow">Step 1 · Plan</span><h2>{projectDone ? "Your project is ready" : "Create your first project"}</h2></div>{projectDone && <span className="setup-done">Complete</span>}</div>
          {projectDone ? <p><Link to={"/projects/" + project!.id}>{project!.key} · {project!.name} <ArrowRight size={15}/></Link></p> : <><p>Projects keep goals and delivery work together.</p><Form submit="Create project" onSave={async (data) => { await write(path + "/projects", "POST", { name: field(data, "name"), key: field(data, "key").toUpperCase(), description: field(data, "description") }); }}><div className="guided-form-grid"><label>Project name<input name="name" required maxLength={100} placeholder="e.g. Developer platform"/></label><label>Project key<input name="key" required pattern="[A-Za-z][A-Za-z0-9]{1,9}" maxLength={10} title="2 to 10 letters or digits, starting with a letter" placeholder="e.g. DEV"/></label></div><label>Description <textarea name="description" maxLength={2000} placeholder="What is this team building?"/></label></Form></>}
        </div></li>
      <li className={issueDone ? "guided-step is-done" : projectDone ? "guided-step is-current" : "guided-step"}>
        <StepMark done={issueDone} index={1}/><div className="guided-step-content"><div className="guided-step-heading"><div><span className="eyebrow">Step 2 · Track</span><h2>{issueDone ? "Your issue tracker is underway" : "Add your first issue"}</h2></div>{issueDone && <span className="setup-done">Complete</span>}</div>
          {issueDone ? <p>{issueCount} issue{issueCount === 1 ? "" : "s"} now tracked across the workspace.</p> : projectDone ? <><p>Start with a task, bug or follow-up that needs a clear owner.</p><Form submit="Create first issue" onSave={(data) => write(path + "/projects/" + project!.id + "/issues", "POST", { title: field(data, "title"), description: field(data, "description"), status: "todo", priority: "medium" })}><label>Issue title<input name="title" required maxLength={180} placeholder="e.g. Set up the first release checklist"/></label><label>What needs to happen?<textarea name="description" maxLength={20000} placeholder="Add context for your team"/></label></Form></> : <p>Complete the project step first; this issue will belong to that project.</p>}
        </div></li>
      <li className={inviteDone ? "guided-step is-done" : "guided-step"}>
        <StepMark done={inviteDone} index={2}/><div className="guided-step-content"><div className="guided-step-heading"><div><span className="eyebrow">Step 3 · Collaborate</span><h2>{inviteDone ? "An invitation was sent" : "Bring in a teammate"}</h2></div>{inviteDone && <span className="setup-done">Complete</span>}</div>
          {inviteDone ? <p>Your teammate can join after accepting the invitation.</p> : canInvite ? <><p>Invite a teammate with the role they need. Invitations expire after seven days.</p><Form className="guided-invite-form" submit="Send invitation" onSave={async (data) => { await request(path + "/invitations", json("POST", { email: field(data, "email"), role: field(data, "role") }), session.access_token); update({ invitationSent: true }); }}><label>Email address<input name="email" type="email" required placeholder="teammate@example.com"/></label><label>Role<select name="role" defaultValue="developer">{roles.map((role) => <option key={role}>{role}</option>)}</select></label></Form></> : <><p>Ask a workspace owner or administrator to invite your teammates.</p><Link className="dashboard-secondary-action" to="/team">View team <ArrowRight size={15}/></Link></>}
        </div></li>
      <li className={repositoryDone ? "guided-step is-done" : "guided-step"}>
        <StepMark done={repositoryDone} index={3}/><div className="guided-step-content"><div className="guided-step-heading"><div><span className="eyebrow">Step 4 · Add context</span><h2>{repositoryDone ? "Repository context is connected" : "Connect a repository"}</h2></div>{repositoryDone && <span className="setup-done">Complete</span>}</div>
          {repositoryDone ? <p>{repositories.data?.[0].slug} · {repositories.data?.[0].mode === "fixture" ? "clearly labeled synthetic sample" : "connected repository"}</p> : <><p>Connect an approved repository, or use the local synthetic sample to explore the workflow without external access.</p>{workspace.role !== "viewer" && <button className="primary" onClick={() => void connectSample()} disabled={connecting}>{connecting ? "Connecting…" : "Connect synthetic sample"}</button>}<Link className="guided-text-link" to="/repositories">Open repository settings <ArrowRight size={14}/></Link>{repositoryError && <ErrorNotice error={repositoryError} retry={() => void connectSample()}/>}</>}
        </div></li>
      <li className={aiDone ? "guided-step is-done" : "guided-step"}>
        <StepMark done={aiDone} index={4}/><div className="guided-step-content"><div className="guided-step-heading"><div><span className="eyebrow">Step 5 · Explore</span><h2>{aiDone ? "You’ve explored the AI studio" : "See how the AI tools work"}</h2></div>{aiDone && <span className="setup-done">Complete</span>}</div>
          <p>{capabilities.data?.provider === "demo" ? "This workspace uses deterministic demo AI. No external provider receives code or messages." : "AI review and repository intelligence are available in the workspace."}</p>
          <Link className="dashboard-secondary-action" to="/intelligence" onClick={() => update({ exploredAi: true })}>Explore AI studio <ArrowRight size={15}/></Link>
        </div></li>
    </ol>
    <div className="guided-footer"><Link className="dashboard-inline-link" to="/overview">Return to overview</Link><button className="text-action" onClick={finish}>Skip for now</button></div>
  </section>;
}

function StepMark({ done, index }: { done: boolean; index: number }) {
  const Icon = icons[index];
  return <span className={"guided-step-mark " + (done ? "complete" : "")} aria-hidden="true">{done ? <Check size={17}/> : <Icon size={17}/>}</span>;
}
