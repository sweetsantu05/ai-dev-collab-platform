import { useEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowUpRight, FolderGit2, Plus, Search } from "lucide-react";
import {
  base,
  useRead,
  useWrite,
  type Context,
  type Member,
} from "./Workspace";
import { Heading, Form, field, Loading, ErrorNotice } from "./ui";
import { request, json } from "./api";
import { useQueryClient } from "@tanstack/react-query";
import { ProjectSettings, type Project } from "./ProjectSettings";
import "./styles/projects-premium.css";
export type Issue = {
  id: string;
  identifier: string;
  title: string;
  description: string;
  status: string;
  priority: string;
  type: string;
  version: number;
  assignee_id: string | null;
  sprint_id: string | null;
  position: number;
  labels: string[];
  estimate: number;
  due_date: string | null;
};
type Sprint = {
  id: string;
  name: string;
  goal: string;
  status: string;
  start_date: string;
  end_date: string;
};
const statuses = [
  "backlog",
  "todo",
  "in_progress",
  "in_review",
  "testing",
  "done",
  "cancelled",
];
const readable = (s: string) => s.replaceAll("_", " ");
function Options({ values }: { values: string[] }) {
  return (
    <>
      {values.map((s) => (
        <option key={s} value={s}>
          {readable(s)}
        </option>
      ))}
    </>
  );
}
export function Projects({ workspace, session }: Context) {
  const path = base(workspace) + "/projects",
    q = useRead<Project[]>(path, session),
    write = useWrite(session);
  const [adding, setAdding] = useState(false),
    [search, setSearch] = useState(""),
    [statusFilter, setStatusFilter] = useState("all"),
    [layout, setLayout] = useState<"grid" | "list">("grid");
  return (
    <>
      <Heading section={workspace.name} title="Projects">
        {workspace.role !== "viewer" && (
          <button className="primary" onClick={() => setAdding(!adding)}>
            <Plus size={16} />
            {adding ? "Close form" : "New project"}
          </button>
        )}
      </Heading>
      {adding && (
        <div className="panel">
          <h2>Create project</h2>
          <Form
            submit="Create project"
            onSave={async (d) => {
              await write(path, "POST", {
                name: field(d, "name"),
                key: field(d, "key").toUpperCase(),
                description: field(d, "description"),
              });
              setAdding(false);
            }}
          >
            <div className="columns">
              <label>
                Project name
                <input required name="name" maxLength={120} />
              </label>
              <label>
                Project key
                <input
                  required
                  name="key"
                  pattern="[A-Za-z][A-Za-z0-9]{1,9}"
                  title="2 to 10 letters or digits, starting with a letter"
                  maxLength={10}
                />
              </label>
            </div>
            <label>
              Description
              <textarea name="description" maxLength={2000} />
            </label>
          </Form>
        </div>
      )}
      <div className="filter">
        <Search size={16} />
        <input
          aria-label="Filter projects"
          placeholder="Filter projects…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select aria-label="Filter project status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="all">All statuses</option>
          {(["active", "planned", "on_hold", "completed", "archived"] as const).map((status) => <option key={status} value={status}>{readable(status)}</option>)}
        </select>
        <div className="view-toggle" aria-label="Project layout">
          <button aria-pressed={layout === "grid"} onClick={() => setLayout("grid")}>Grid</button>
          <button aria-pressed={layout === "list"} onClick={() => setLayout("list")}>List</button>
        </div>
      </div>
      {q.isPending ? (
        <Loading />
      ) : q.error ? (
        <ErrorNotice error={q.error} retry={q.refetch} />
      ) : (
        <div className={layout === "grid" ? "project-grid" : "project-list"}>
          {q.data
            .filter((p) => `${p.name} ${p.key} ${p.description}`.toLowerCase().includes(search.toLowerCase()) && (statusFilter === "all" || p.status === statusFilter))
            .map((p) => (
              <Link
                key={p.id}
                className="project-card"
                to={"/projects/" + p.id}
              >
                <FolderGit2 size={23} />
                <small>{p.key}</small>
                <h2>{p.name}</h2>
                <p>{p.description}</p>
                <footer>
                  <span className={`project-status status-${p.status}`}>{readable(p.status)}</span>
                  <ArrowUpRight size={16} />
                </footer>
              </Link>
            ))}
          {!q.data.some((p) => `${p.name} ${p.key} ${p.description}`.toLowerCase().includes(search.toLowerCase()) && (statusFilter === "all" || p.status === statusFilter)) && <p>{search || statusFilter !== "all" ? "No matching projects." : "No projects yet."}</p>}
        </div>
      )}
    </>
  );
}
export function ProjectPage(ctx: Context) {
  const { id } = useParams(),
    path = base(ctx.workspace) + "/projects/" + id;
  const q = useRead<Project>(path, ctx.session);
  if (q.isPending) return <Loading />;
  if (q.error) return <ErrorNotice error={q.error} retry={q.refetch} />;
  return (
    <>
      <Link className="backlink" to="/projects">
        ← Projects
      </Link>
      <Heading section={q.data.key} title={q.data.name}>
        <span className={`project-status status-${q.data.status}`}>{readable(q.data.status)}</span>
      </Heading>
      {q.data.description && <p className="project-intro">{q.data.description}</p>}
      <ProjectSettings {...ctx} path={path} project={q.data} />
      <Board
        key={path}
        {...ctx}
        path={path}
        archived={q.data.status === "archived"}
      />
    </>
  );
}
function Board({
  workspace,
  session,
  path,
  archived,
}: Context & { path: string; archived: boolean }) {
  const sprints = useRead<Sprint[]>(path + "/sprints", session),
    members = useRead<Member[]>(base(workspace) + "/members", session),
    write = useWrite(session);
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") ?? "Overview",
    selected = params.get("issue");
  const [adding, setAdding] = useState(false),
    [search, setSearch] = useState(""),
    [priority, setPriority] = useState(""),
    [statusFilter, setStatusFilter] = useState(""),
    [sprintFilter, setSprintFilter] = useState(""),
    [sort, setSort] = useState("position"),
    [mine, setMine] = useState(false),
    [kind, setKind] = useState(""),
    [label, setLabel] = useState(""),
    [assignee, setAssignee] = useState(""),
    [moving, setMoving] = useState(false),
    [moveError, setMoveError] = useState<unknown>(null);
  const [pageState, setPageState] = useState({ signature: "", offset: 0 });
  const filters = new URLSearchParams({ limit: "51", sort });
  if (search) filters.set("q", search);
  if (priority) filters.set("priority", priority);
  if (statusFilter) filters.set("status", statusFilter);
  if (sprintFilter) filters.set("sprint_id", sprintFilter);
  if (kind) filters.set("type", kind);
  if (label) filters.set("label", label);
  if (mine || assignee)
    filters.set("assignee_id", mine ? session.user.id : assignee);
  if (tab === "Backlog") filters.set("status", "backlog");
  const signature = filters.toString();
  // A changed filter starts at page one without showing a stale page's rows.
  const offset = pageState.signature === signature ? pageState.offset : 0;
  filters.set("offset", String(offset));
  const issuePath = path + "/issues?" + filters.toString();
  const issues = useRead<Issue[]>(issuePath, session);
  const editable = workspace.role !== "viewer" && !archived,
    client = useQueryClient();
  async function move(
    issue: Issue,
    status: string,
    anchor?: { before_id?: string; after_id?: string },
  ) {
    if (
      !editable ||
      moving ||
      (issue.status === status && anchor === undefined)
    )
      return;
    let position =
      Math.max(
        0,
        ...(issues.data ?? [])
          .filter((i) => i.status === status)
          .map((i) => i.position),
      ) + 1024;
    setMoving(true);
    setMoveError(null);
    const lane = (issues.data ?? []).filter((i) => i.status === status);
    const target = lane.find(
      (i) => i.id === (anchor?.before_id ?? anchor?.after_id),
    );
    if (target) position = target.position + (anchor?.before_id ? -0.5 : 0.5);
    const key = [session.user.id, issuePath];
    await client.cancelQueries({ queryKey: key });
    const before = client.getQueryData<Issue[]>(key);
    client.setQueryData<Issue[]>(key, (list) =>
      list?.map((i) =>
        i.id === issue.id ? { ...i, status, position: position! } : i,
      ),
    );
    try {
      await request(
        path + "/issues/" + issue.id + "/move",
        json("POST", { version: issue.version, status, ...anchor }),
        session.access_token,
      );
    } catch (e) {
      client.setQueryData(key, before);
      setMoveError(e);
    } finally {
      await client.invalidateQueries({ queryKey: [session.user.id] });
      setMoving(false);
    }
  }
  const list = (issues.data ?? [])
    .slice(0, 50)
    .sort((a, b) => a.position - b.position || a.id.localeCompare(b.id));
  const open = (id: string) => setParams((current) => {
    const next = new URLSearchParams(current);
    next.set("tab", tab);
    next.set("issue", id);
    return next;
  });
  return (
    <>
      <div className="toolbar">
        <nav className="tabs" aria-label="Project views">
          {["Overview", "Board", "Issues", "Backlog", "Sprints"].map((t) => (
            <button
              key={t}
              aria-current={tab === t ? "page" : undefined}
              onClick={() => setParams({ tab: t })}
            >
              {t}
            </button>
          ))}
        </nav>
        {editable && tab !== "Sprints" && (
          <button className="primary" onClick={() => setAdding(!adding)}>
            <Plus size={16} />
            {adding ? "Close form" : "New issue"}
          </button>
        )}
      </div>
      {tab === "Sprints" ? (
        <Sprints {...{ workspace, session, path }} readOnly={archived} />
      ) : tab === "Overview" ? (
        <ProjectOverview {...{ workspace, session, path }} archived={archived} onOpenIssue={open} />
      ) : (
        <>
          {adding && (
            <div className="panel">
              <h2>Create issue</h2>
              <Form
                submit="Create issue"
                onSave={async (d) => {
                  await write(path + "/issues", "POST", {
                    title: field(d, "title"),
                    description: field(d, "description"),
                    priority: field(d, "priority"),
                    status: field(d, "status"),
                    assignee_id: field(d, "assignee") || null,
                  });
                  setAdding(false);
                }}
              >
                <label>
                  Issue title
                  <input name="title" required maxLength={200} />
                </label>
                <label>
                  Description
                  <textarea name="description" />
                </label>
                <div className="columns">
                  <label>
                    Priority
                    <select name="priority" defaultValue="medium">
                      <Options values={["low", "medium", "high", "urgent"]} />
                    </select>
                  </label>
                  <label>
                    Status
                    <select name="status" defaultValue="todo">
                      <Options values={statuses} />
                    </select>
                  </label>
                  <label>
                    Assignee
                    <select name="assignee">
                      <option value="">Unassigned</option>
                      {members.data?.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.name}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
              </Form>
            </div>
          )}
          <div className="toolbar">
            <div className="filter">
              <Search size={16} />
              <input
                aria-label="Search issues"
                placeholder="Search issues…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <select
              aria-label="Filter priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
            >
              <option value="">All priorities</option>
              <Options values={["low", "medium", "high", "urgent"]} />
            </select>
            <select aria-label="Filter status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All statuses</option>
              <Options values={statuses} />
            </select>
            <select aria-label="Filter sprint" value={sprintFilter} onChange={(e) => setSprintFilter(e.target.value)}>
              <option value="">All sprints</option>
              {sprints.data?.map((sprint) => <option key={sprint.id} value={sprint.id}>{sprint.name}</option>)}
            </select>
            <select aria-label="Sort issues" value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="position">Board order</option>
              <option value="updated">Recently updated</option>
              <option value="due">Due date</option>
            </select>
            <select
              aria-label="Filter issue type"
              value={kind}
              onChange={(e) => setKind(e.target.value)}
            >
              <option value="">All types</option>
              <Options
                values={[
                  "task",
                  "bug",
                  "feature",
                  "improvement",
                  "technical_debt",
                ]}
              />
            </select>
            <select
              aria-label="Filter assignee"
              value={assignee}
              onChange={(e) => setAssignee(e.target.value)}
            >
              <option value="">All assignees</option>
              {members.data?.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
            <input
              aria-label="Filter label"
              placeholder="Exact label"
              value={label}
              onChange={(e) => setLabel(e.target.value)}
            />
            <label className="check">
              <input
                type="checkbox"
                checked={mine}
                onChange={(e) => setMine(e.target.checked)}
              />{" "}
              Assigned to me
            </label>
          </div>
          <nav className="toolbar" aria-label="Issue pages">
            <button
              disabled={offset === 0 || issues.isFetching || moving}
              onClick={() =>
                setPageState({ signature, offset: Math.max(0, offset - 50) })
              }
            >
              Previous issues
            </button>
            <span role="status">
              Page {Math.floor(offset / 50) + 1} · {list.length} matching issues
              on this page
            </span>
            <button
              disabled={
                (issues.data?.length ?? 0) <= 50 || issues.isFetching || moving
              }
              onClick={() => setPageState({ signature, offset: offset + 50 })}
            >
              Next issues
            </button>
          </nav>
          {moveError != null && <ErrorNotice error={moveError} />}
          {issues.isPending ? (
            <Loading />
          ) : issues.error ? (
            <ErrorNotice error={issues.error} retry={issues.refetch} />
          ) : tab === "Board" ? (
            <div className="board">
              {statuses.map((s) => (
                <section
                  className="lane"
                  key={s}
                  onDragOver={(e) => {
                    if (editable) e.preventDefault();
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    const issue = list.find(
                      (i) => i.id === e.dataTransfer.getData("text/plain"),
                    );
                    if (issue) void move(issue, s);
                  }}
                >
                  <h2 className="lane-title">
                    {readable(s)}{" "}
                    <small>{list.filter((i) => i.status === s).length}</small>
                  </h2>
                  {list
                    .filter((i) => i.status === s)
                    .map((i) => (
                      <article
                        key={i.id}
                        className="ticket"
                        draggable={editable && !moving}
                        onDragOver={(e) => {
                          if (editable) e.preventDefault();
                        }}
                        onDrop={(e) => {
                          e.preventDefault();
                          e.stopPropagation();
                          const dragged = list.find(
                            (row) =>
                              row.id === e.dataTransfer.getData("text/plain"),
                          );
                          if (dragged && dragged.id !== i.id)
                            void move(dragged, s, { before_id: i.id });
                        }}
                        onDragStart={(e) =>
                          e.dataTransfer.setData("text/plain", i.id)
                        }
                      >
                        <small>{i.identifier}</small>
                        <button
                          className="ticket-title"
                          onClick={() => open(i.id)}
                        >
                          {i.title}
                        </button>
                        <span className="pill">{i.priority}</span>
                        {editable && (
                          <select
                            aria-label={"Move " + i.identifier}
                            disabled={moving}
                            value={i.status}
                            onChange={(e) => void move(i, e.target.value)}
                          >
                            <Options values={statuses} />
                          </select>
                        )}
                        {editable && (
                          <div>
                            <button
                              disabled={
                                moving ||
                                list.filter((x) => x.status === s)[0]?.id ===
                                  i.id
                              }
                              aria-label={"Reorder earlier " + i.identifier}
                              onClick={() => {
                                const lane = list.filter((x) => x.status === s),
                                  index = lane.findIndex((x) => x.id === i.id);
                                if (index > 0)
                                  void move(i, s, {
                                    before_id: lane[index - 1].id,
                                  });
                              }}
                            >
                              ↑
                            </button>
                            <button
                              disabled={
                                moving ||
                                list.filter((x) => x.status === s).at(-1)
                                  ?.id === i.id
                              }
                              aria-label={"Reorder later " + i.identifier}
                              onClick={() => {
                                const lane = list.filter((x) => x.status === s),
                                  index = lane.findIndex((x) => x.id === i.id);
                                if (index < lane.length - 1)
                                  void move(i, s, {
                                    after_id: lane[index + 1].id,
                                  });
                              }}
                            >
                              ↓
                            </button>
                          </div>
                        )}
                      </article>
                    ))}
                </section>
              ))}
            </div>
          ) : (
            <div className="panel">
              {list
                .filter((i) => tab !== "Backlog" || i.status === "backlog")
                .map((i) => (
                  <button
                    key={i.id}
                    className="row stretch"
                    onClick={() => open(i.id)}
                  >
                    <small>{i.identifier}</small>
                    <b>{i.title}</b>
                    <span className="pill">{readable(i.status)}</span>
                  </button>
                ))}
              {!list.some(
                (i) => tab !== "Backlog" || i.status === "backlog",
              ) && <p>No matching issues.</p>}
            </div>
          )}
        </>
      )}
      {selected && (
        <IssueDetail
          {...{ workspace, session, path }}
          id={selected}
          members={members.data ?? []}
          sprints={sprints.data ?? []}
          archived={archived}
          close={() => setParams((current) => {
            const next = new URLSearchParams(current);
            next.delete("issue");
            return next;
          })}
        />
      )}
    </>
  );
}
function ProjectOverview({
  workspace,
  session,
  path,
  archived,
  onOpenIssue,
}: Context & { path: string; archived: boolean; onOpenIssue: (id: string) => void }) {
  const projectId = path.split("/").at(-1)!;
  const data = useRead<{
    open_issues: number;
    completed_issues: number;
    overdue_issues: number;
    status_counts: Record<string, number>;
    recent_activity: { id: string; summary: string; created_at: string; issue_id: string | null }[];
    upcoming_deadlines: Issue[];
  }>(base(workspace) + "/dashboard?project_id=" + encodeURIComponent(projectId), session);
  if (archived) return <section className="project-surface project-archive-note"><h2>Archived project</h2><p>Project metrics are paused for archived work. Browse its issues and history in the Issues view.</p><Link to={path + "?tab=Issues"}>Browse archived project issues</Link></section>;
  if (data.isPending) return <Loading />;
  if (data.error) return <ErrorNotice error={data.error} retry={data.refetch} />;
  const value = data.data;
  return (
    <section className="project-overview" aria-label="Project overview">
      <div className="project-metrics">
        <article><span>Open issues</span><strong>{value.open_issues}</strong><small>Across active work</small></article>
        <article><span>Completed</span><strong>{value.completed_issues}</strong><small>Issues marked done</small></article>
        <article><span>Overdue</span><strong>{value.overdue_issues}</strong><small>Open issues past due</small></article>
      </div>
      <div className="project-overview-columns">
        <section className="project-surface">
          <header><div><span className="eyebrow">PROJECT HEALTH</span><h2>Work by status</h2></div></header>
          {Object.entries(value.status_counts).length ? <ul className="status-breakdown">
            {statuses.filter((status) => value.status_counts[status]).map((status) => <li key={status}><span>{readable(status)}</span><progress value={value.status_counts[status]} max={Math.max(...Object.values(value.status_counts), 1)} /><b>{value.status_counts[status]}</b></li>)}
          </ul> : <p className="project-empty">No active issues yet. Create an issue to start tracking work.</p>}
        </section>
        <section className="project-surface">
          <header><div><span className="eyebrow">TEAM ACTIVITY</span><h2>Recent updates</h2></div></header>
          {value.recent_activity.length ? <ol className="project-activity">{value.recent_activity.slice(0, 6).map((event) => <li key={event.id}><span className="activity-dot"/><div><p>{event.summary}</p><small>{new Date(event.created_at).toLocaleString()}</small></div></li>)}</ol> : <p className="project-empty">Project updates will appear here as work moves forward.</p>}
        </section>
      </div>
      <section className="project-surface project-deadlines">
        <header><div><span className="eyebrow">UP NEXT</span><h2>Upcoming work</h2></div><Link className="subtle" to={path + "?tab=Issues"}>View all issues</Link></header>
        {value.upcoming_deadlines.length ? <div className="project-issue-list">{value.upcoming_deadlines.map((issue) => <button className="project-issue-row" key={issue.id} onClick={() => onOpenIssue(issue.id)}><small>{issue.identifier}</small><b>{issue.title}</b><span className="pill">Due {issue.due_date}</span></button>)}</div> : <p className="project-empty">No upcoming due dates.</p>}
      </section>
    </section>
  );
}
function IssueDetail({
  path,
  workspace,
  session,
  id,
  members,
  sprints,
  archived,
  close,
}: Context & {
  path: string;
  id: string;
  members: Member[];
  sprints: Sprint[];
  archived: boolean;
  close: () => void;
}) {
  const url = path + "/issues/" + id,
    q = useRead<Issue>(url, session),
    comments = useRead<{ id: string; body: string; created_at: string }[]>(
      url + "/comments",
      session,
    ),
    activity = useRead<{ id: string; summary: string; created_at: string }[]>(
      path + "/activity?issue_id=" + encodeURIComponent(id) + "&limit=30",
      session,
    ),
    write = useWrite(session);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);
  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog && !dialog.open) {
      openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      dialog.showModal();
    }
  }, [id]);
  const dismiss = () => dialogRef.current?.close();
  const onDialogClose = () => {
    close();
    window.requestAnimationFrame(() => openerRef.current?.focus());
  };
  const i = q.data!;
  return (
    <dialog ref={dialogRef} className="issue-drawer" aria-label="Issue details" onClose={onDialogClose}>
      <header className="issue-drawer-header">
        <div><span className="eyebrow">ISSUE DETAILS</span><h2 id="issue-drawer-title">{i?.identifier ?? "Loading issue"}</h2></div>
        <button className="icon-button" aria-label="Close issue details" onClick={dismiss}>×</button>
      </header>
      {q.isPending ? <Loading /> : q.error ? <ErrorNotice error={q.error} retry={q.refetch} /> : <>
      <div className="panel">
        <small className="eyebrow">{i.identifier}</small>
        <h2>{i.title}</h2>
        {workspace.role === "viewer" || archived ? (
          <p>
            {i.description} · {readable(i.status)}
          </p>
        ) : (
          <Form
            key={i.version}
            submit="Save issue"
            reset={false}
            onSave={(d) =>
              write(url, "PATCH", {
                version: i.version,
                title: field(d, "title"),
                description: field(d, "description"),
                status: field(d, "status"),
                priority: field(d, "priority"),
                type: field(d, "type"),
                sprint_id: field(d, "sprint") || null,
                assignee_id: field(d, "assignee") || null,
                labels: field(d, "labels")
                  .split(",")
                  .map((s) => s.trim())
                  .filter(Boolean),
                estimate: Number(field(d, "estimate")),
                due_date: field(d, "due_date") || null,
              })
            }
          >
            <label>
              Issue title
              <input
                name="title"
                defaultValue={i.title}
                required
                maxLength={200}
              />
            </label>
            <label>
              Description
              <textarea name="description" defaultValue={i.description} />
            </label>
            <div className="columns">
              <label>
                Status
                <select name="status" defaultValue={i.status}>
                  <Options values={statuses} />
                </select>
              </label>
              <label>
                Priority
                <select name="priority" defaultValue={i.priority}>
                  <Options values={["low", "medium", "high", "urgent"]} />
                </select>
              </label>
              <label>
                Type
                <select name="type" defaultValue={i.type}>
                  <Options
                    values={[
                      "task",
                      "bug",
                      "feature",
                      "improvement",
                      "technical_debt",
                    ]}
                  />
                </select>
              </label>
              <label>
                Labels (comma separated)
                <input
                  name="labels"
                  defaultValue={i.labels.join(", ")}
                  maxLength={800}
                />
              </label>
              <label>
                Estimate
                <input
                  name="estimate"
                  type="number"
                  min={0}
                  max={10000}
                  required
                  defaultValue={i.estimate}
                />
              </label>
              <label>
                Due date
                <input
                  name="due_date"
                  type="date"
                  defaultValue={i.due_date ?? ""}
                />
              </label>
              <label>
                Assignee
                <select name="assignee" defaultValue={i.assignee_id ?? ""}>
                  <option value="">Unassigned</option>
                  {members.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Sprint
                <select name="sprint" defaultValue={i.sprint_id ?? ""}>
                  <option value="">No sprint</option>
                  {sprints.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </Form>
        )}
        {workspace.role !== "viewer" && !archived && (
          <Form
            submit="Archive issue"
            onSave={async () => {
              if (window.confirm("Archive " + i.identifier + "?")) {
                await write(url, "PATCH", {
                  version: i.version,
                  archived: true,
                });
                dismiss();
              }
            }}
          >
            <span>Archived issues are removed from the active board.</span>
          </Form>
        )}
      </div>
      <div className="panel">
        <h2>Comments</h2>
        {comments.error ? (
          <ErrorNotice error={comments.error} retry={comments.refetch} />
        ) : comments.isPending ? (
          <Loading />
        ) : comments.data.length ? (
          comments.data.map((c) => (
            <div className="comment" key={c.id}>
              <small>{new Date(c.created_at).toLocaleString()}</small>
              <p>{c.body}</p>
            </div>
          ))
        ) : (
          <p>No comments yet.</p>
        )}
        {workspace.role !== "viewer" && !archived && (
          <Form
            submit="Add comment"
            onSave={(d) =>
              write(url + "/comments", "POST", { body: field(d, "body") })
            }
          >
            <label>
              Comment
              <textarea name="body" required />
            </label>
          </Form>
        )}
      </div>
      <section className="panel issue-history">
        <h2>Activity</h2>
        {activity.isPending ? <Loading /> : activity.error ? <ErrorNotice error={activity.error} retry={activity.refetch} /> : activity.data.length ? <ol>{activity.data.map((event) => <li key={event.id}><p>{event.summary}</p><small>{new Date(event.created_at).toLocaleString()}</small></li>)}</ol> : <p>No activity yet.</p>}
      </section>
      </>}
    </dialog>
  );
}
function Sprints({
  workspace,
  session,
  path,
  readOnly = false,
}: Context & { path: string; readOnly?: boolean }) {
  const url = path + "/sprints",
    q = useRead<Sprint[]>(url, session),
    write = useWrite(session),
    editable = workspace.role !== "viewer" && !readOnly;
  return (
    <>
      {editable && (
        <div className="panel">
          <h2>Create sprint</h2>
          <Form
            submit="Create sprint"
            onSave={(d) =>
              write(url, "POST", {
                name: field(d, "name"),
                goal: field(d, "goal"),
                start_date: field(d, "start"),
                end_date: field(d, "end"),
              })
            }
          >
            <div className="columns">
              <label>
                Sprint name
                <input name="name" required />
              </label>
              <label>
                Start date
                <input type="date" name="start" required />
              </label>
              <label>
                End date
                <input type="date" name="end" required />
              </label>
            </div>
            <label>
              Sprint goal
              <input name="goal" />
            </label>
          </Form>
        </div>
      )}
      <div className="panel">
        <h2>Sprints</h2>
        {q.isPending ? (
          <Loading />
        ) : q.error ? (
          <ErrorNotice error={q.error} retry={q.refetch} />
        ) : q.data.length ? (
          q.data.map((s) => (
            <article key={s.id} className="row sprint-row">
              <div>
                <b>{s.name}</b>
                <small>
                  {s.start_date} – {s.end_date}
                </small>
                <p>{s.goal}</p>
              </div>
              <span className="pill">{s.status}</span>
              <SprintProgress path={path} session={session} sprint={s} />
              {editable && s.status !== "completed" && (
                <Form
                  submit={
                    s.status === "active" ? "Complete sprint" : "Start sprint"
                  }
                  onSave={() =>
                    write(url + "/" + s.id, "PATCH", {
                      status: s.status === "active" ? "completed" : "active",
                    })
                  }
                >
                  <></>
                </Form>
              )}
            </article>
          ))
        ) : (
          <p>No sprints yet.</p>
        )}
      </div>
    </>
  );
}

function SprintProgress({
  path,
  session,
  sprint,
}: {
  path: string;
  session: Context["session"];
  sprint: Sprint;
}) {
  const progress = useRead<{
    issues: number;
    completed: number;
    estimate: number;
    completed_estimate: number;
  }>(path + "/sprints/" + sprint.id + "/progress", session);
  if (progress.isPending) return <Loading />;
  if (progress.error)
    return <ErrorNotice error={progress.error} retry={progress.refetch} />;
  const value = progress.data;
  return (
    <section className="sprint-progress" aria-label={sprint.name + " progress"}>
      <progress
        aria-label={sprint.name + " issue completion"}
        value={value.completed}
        max={value.issues || 1}
      />
      <p>
        {value.completed} of {value.issues} issues completed ·{" "}
        {value.completed_estimate} of {value.estimate} estimate points completed
      </p>
      {!value.issues && <small>No issues in this sprint.</small>}
    </section>
  );
}
