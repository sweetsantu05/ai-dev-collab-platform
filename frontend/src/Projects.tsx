import { useEffect, useId, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowUpRight, ChevronDown, FolderGit2, Plus, Search } from "lucide-react";
import {
  base,
  useRead,
  useWrite,
  type Context,
  type Member,
} from "./workspaceData";
import { Heading, Form, field, Loading, ErrorNotice } from "./ui";
import { request, json } from "./api";
import { useQueryClient } from "@tanstack/react-query";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ProjectSettings, type Project } from "./ProjectSettings";
import { IssueRepositoryReferences, ProjectRepositories } from "./WorkReferences";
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
  parent_id: string | null;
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
  const [params, setParams] = useSearchParams();
  const adding = params.get("create") === "1" && workspace.role !== "viewer";
  const setAdding = (next: boolean) => setParams((current) => {
    const updated = new URLSearchParams(current);
    if (next) updated.set("create", "1");
    else updated.delete("create");
    return updated;
  }, { replace: !next });
  const [search, setSearch] = useState(""),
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
                <input required name="name" maxLength={120} autoFocus />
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
  const filterId = useId();
  const sprints = useRead<Sprint[]>(path + "/sprints", session),
    members = useRead<Member[]>(base(workspace) + "/members", session),
    write = useWrite(session);
  const [params, setParams] = useSearchParams();
  const tab = params.get("tab") ?? "Overview",
    selected = params.get("issue");
  const [adding, setAdding] = useState(false),
    [createStatus, setCreateStatus] = useState("todo"),
    [search, setSearch] = useState(""),
    [priority, setPriority] = useState(""),
    [statusFilter, setStatusFilter] = useState(""),
    [sprintFilter, setSprintFilter] = useState(""),
    [sort, setSort] = useState("position"),
    [mine, setMine] = useState(false),
    [kind, setKind] = useState(""),
    [label, setLabel] = useState(""),
    [assignee, setAssignee] = useState(""),
    [filtersOpen, setFiltersOpen] = useState(false),
    [moving, setMoving] = useState(false),
    [moveError, setMoveError] = useState<unknown>(null),
    [dropTarget, setDropTarget] = useState<string | null>(null),
    [collapsed, setCollapsed] = useState<string[]>([]);
  const activeFilterCount = [priority, statusFilter, sprintFilter, kind, label, mine || assignee, sort !== "position"].filter(Boolean).length;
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
  const countFilters = new URLSearchParams(filters);
  countFilters.delete("limit");
  countFilters.delete("offset");
  countFilters.delete("sort");
  const issueCounts = useRead<Record<string, number>>(
    path + "/issues/counts?" + countFilters.toString(),
    session,
  );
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
  const list = (issues.data ?? []).slice(0, 50);
  if (sort === "position") list.sort((a, b) => a.position - b.position || a.id.localeCompare(b.id));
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
        <Link className="ghost" to={"/intelligence?view=knowledge&project=" + encodeURIComponent(path.split("/").at(-1) ?? "")}>
          Project knowledge
        </Link>
        {editable && tab !== "Sprints" && (
        <button className="primary" onClick={() => { setCreateStatus("todo"); setAdding(!adding); }}>
            <Plus size={16} />
            {adding ? "Close form" : "New issue"}
          </button>
        )}
      </div>
      {tab === "Sprints" ? (
        <Sprints {...{ workspace, session, path }} readOnly={archived} onOpenIssue={open} />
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
            <select name="status" value={createStatus} onChange={(e) => setCreateStatus(e.target.value)}>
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
          <div className={"toolbar issue-filter-toolbar" + (filtersOpen ? " filters-open" : "")}>
            <div className="issue-filter-top">
            <div className="filter">
              <Search size={16} />
              <input
                aria-label="Search issues"
                placeholder="Search issues…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <button type="button" className="issue-filter-toggle" aria-expanded={filtersOpen} aria-controls={filterId} onClick={() => setFiltersOpen((open) => !open)}>
              Filters{activeFilterCount > 0 && <span>{activeFilterCount} active</span>}<ChevronDown size={15} aria-hidden="true" />
            </button>
            </div>
            <div id={filterId} className="issue-filter-options">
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
              Page {Math.floor(offset / 50) + 1} · {issueCounts.isPending ? `${list.length} loaded` : issueCounts.error ? `${list.length} loaded; total unavailable` : `${Object.values(issueCounts.data ?? {}).reduce((sum, count) => sum + count, 0)} matching issues`}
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
          {issueCounts.error && <ErrorNotice error={issueCounts.error} retry={issueCounts.refetch} />}
          {issues.isPending ? (
            <Loading />
          ) : issues.error ? (
            <ErrorNotice error={issues.error} retry={issues.refetch} />
          ) : tab === "Board" ? (
            <div className="board board-premium" role="region" aria-label="Kanban board" tabIndex={0}>
              {statuses.map((s) => (
                <section
                  className={`lane${dropTarget === s ? " lane-target" : ""}${collapsed.includes(s) ? " lane-collapsed" : ""}`}
                  key={s}
                  onDragEnter={() => { if (editable) setDropTarget(s); }}
                  onDragOver={(e) => {
                    if (editable) e.preventDefault();
                  }}
                  onDragLeave={(e) => {
                    if (e.relatedTarget instanceof Node && !e.currentTarget.contains(e.relatedTarget)) setDropTarget(null);
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDropTarget(null);
                    const issue = list.find(
                      (i) => i.id === e.dataTransfer.getData("text/plain"),
                    );
                    if (issue) void move(issue, s);
                  }}
                >
                  <div className="lane-header">
                    <h2 className="lane-title"><button className="lane-collapse" aria-expanded={!collapsed.includes(s)} onClick={() => setCollapsed((current) => current.includes(s) ? current.filter((item) => item !== s) : [...current, s])}><ChevronDown size={15} aria-hidden="true"/><span>{readable(s)}</span><small title={issueCounts.data ? `${issueCounts.data[s] ?? 0} matching issues` : "Matching issues on the loaded page"}>{issueCounts.data?.[s] ?? list.filter((i) => i.status === s).length}</small></button></h2>
                    {editable && <button className="lane-add" aria-label={`Create issue in ${readable(s)}`} onClick={() => { setCreateStatus(s); setAdding(true); }}><Plus size={15} aria-hidden="true"/></button>}
                  </div>
                  {!collapsed.includes(s) && <div className="lane-body">{list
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
                        onDragStart={(e) => { e.dataTransfer.setData("text/plain", i.id); setDropTarget(s); }}
                        onDragEnd={() => setDropTarget(null)}
                      >
                        <div className="ticket-meta"><small>{i.identifier}</small><span className={`issue-type type-${i.type}`}>{readable(i.type)}</span></div>
                        <button
                          className="ticket-title"
                          data-issue-id={i.id}
                          onClick={() => open(i.id)}
                        >
                          {i.title}
                        </button>
                        <div className="ticket-footer"><span className={`pill priority-${i.priority}`}>{i.priority}</span>{members.data?.find((member) => member.id === i.assignee_id) ? <span className="assignee-badge" title={members.data.find((member) => member.id === i.assignee_id)?.name}>{members.data.find((member) => member.id === i.assignee_id)?.name.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase()}</span> : <span className="unassigned-label">Unassigned</span>}</div>
                        {!!i.labels.length && <div className="ticket-labels">{i.labels.slice(0, 3).map((tag) => <span key={tag}>{tag}</span>)}</div>}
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
                    ))}</div>}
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
                    data-issue-id={i.id}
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
          onOpenIssue={open}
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
      <ProjectRepositories workspace={workspace} path={path} session={session} editable={!archived && workspace.role !== "viewer"} />
      <section className="project-surface project-deadlines">
        <header><div><span className="eyebrow">UP NEXT</span><h2>Upcoming work</h2></div><Link className="subtle" to={path + "?tab=Issues"}>View all issues</Link></header>
        {value.upcoming_deadlines.length ? <div className="project-issue-list">{value.upcoming_deadlines.map((issue) => <button className="project-issue-row" key={issue.id} data-issue-id={issue.id} onClick={() => onOpenIssue(issue.id)}><small>{issue.identifier}</small><b>{issue.title}</b><span className="pill">Due {issue.due_date}</span></button>)}</div> : <p className="project-empty">No upcoming due dates.</p>}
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
  onOpenIssue,
  close,
}: Context & {
  path: string;
  id: string;
  members: Member[];
  sprints: Sprint[];
  archived: boolean;
  onOpenIssue: (id: string) => void;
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
    dependencies = useRead<string[]>(url + "/dependencies", session),
    subscription = useRead<{ subscribed: boolean }>(url + "/subscription", session),
    projectIssues = useRead<Issue[]>(path + "/issues?limit=100&sort=updated", session),
    write = useWrite(session);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const openerRef = useRef<HTMLElement | null>(null);
  const [descriptionText, setDescriptionText] = useState(q.data?.description ?? "");
  const [descriptionPreview, setDescriptionPreview] = useState(false);
  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog && !dialog.open) {
      openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      dialog.showModal();
    }
  }, [id]);
  useEffect(() => {
    if (q.data) setDescriptionText(q.data.description);
  }, [q.data?.id, q.data?.version]);
  const dismiss = () => dialogRef.current?.close();
  const onDialogClose = () => {
    close();
    window.requestAnimationFrame(() => {
      const opener = openerRef.current;
      if (opener?.isConnected) opener.focus();
      else if (opener?.dataset.issueId) {
        Array.from(document.querySelectorAll<HTMLElement>("[data-issue-id]")).find(
          (element) => element.dataset.issueId === opener.dataset.issueId,
        )?.focus();
      }
    });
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
          <><IssueMarkdown body={i.description} /><p className="issue-readonly-status">{readable(i.status)}</p></>
        ) : (
          <Form
            key={i.id + ":" + i.version}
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
            <div className="issue-description-editor">
              <div className="issue-description-heading"><span>Description</span><div className="view-toggle" aria-label="Description mode"><button type="button" aria-pressed={!descriptionPreview} onClick={() => setDescriptionPreview(false)}>Write</button><button type="button" aria-pressed={descriptionPreview} onClick={() => setDescriptionPreview(true)}>Preview</button></div></div>
              {descriptionPreview ? <><input type="hidden" name="description" value={descriptionText} /><div className="issue-markdown-preview" aria-label="Description preview"><IssueMarkdown body={descriptionText} /></div></> : <textarea aria-label="Description" name="description" value={descriptionText} onChange={(e) => setDescriptionText(e.target.value)} />}
            </div>
            <fieldset className="issue-workflow-fields">
              <legend>Workflow</legend>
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
            </fieldset>
            <fieldset className="issue-planning-fields">
              <legend>Planning details</legend>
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
            </fieldset>
          </Form>
        )}
        {workspace.role !== "viewer" && !archived && (
          <Form
            key={i.id}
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
        {subscription.error ? (
          <ErrorNotice error={subscription.error} retry={subscription.refetch} />
        ) : subscription.data && (
          <Form
            key={i.id + "-subscription"}
            submit={subscription.data.subscribed ? "Unsubscribe from issue" : "Subscribe to issue"}
            onSave={() => write(url + "/subscription", subscription.data?.subscribed ? "DELETE" : "PUT")}
          >
            <small>Get notified about comments and status changes.</small>
          </Form>
        )}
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
            key={i.id}
            submit="Add comment"
            onSave={(d) =>
              write(url + "/comments", "POST", {
                body: field(d, "body"),
                mention_ids: field(d, "mention") ? [field(d, "mention")] : [],
              })
            }
          >
            <label>
              Comment
              <textarea name="body" required />
            </label>
            <label>
              Notify a teammate
              <select name="mention">
                <option value="">No mention</option>
                {members.filter(member => member.id !== session.user.id).map(member => (
                  <option key={member.id} value={member.id}>{member.name}</option>
                ))}
              </select>
            </label>
          </Form>
        )}
      </div>
      <IssueHierarchy
        key={"hierarchy-" + i.id}
        path={path}
        issue={i}
        session={session}
        editable={workspace.role !== "viewer" && !archived}
        onOpenIssue={onOpenIssue}
      />
      <section className="panel issue-dependencies">
        <h2>Dependencies</h2>
        {dependencies.isPending ? <Loading /> : dependencies.error ? <ErrorNotice error={dependencies.error} retry={dependencies.refetch} /> : dependencies.data.length ? <ul>{dependencies.data.map((dependencyId) => {
          const dependency = projectIssues.data?.find((candidate) => candidate.id === dependencyId);
          return <li key={dependencyId}>{dependency ? <button className="dependency-link" data-issue-id={dependency.id} onClick={() => onOpenIssue(dependency.id)}><small>{dependency.identifier}</small><span>{dependency.title}</span><span className="pill">{readable(dependency.status)}</span></button> : <span className="dependency-missing">Unavailable issue · {dependencyId}</span>}{workspace.role !== "viewer" && !archived && <Form key={i.id + dependencyId} submit="Remove dependency" onSave={() => write(url + "/dependencies/" + dependencyId, "DELETE")}><></></Form>}</li>;
        })}</ul> : <p className="project-empty">No dependencies linked.</p>}
        {workspace.role !== "viewer" && !archived && <Form key={i.id} submit="Add dependency" onSave={(d) => write(url + "/dependencies", "POST", { depends_on_id: field(d, "depends_on") })}><label>Issue this depends on<select name="depends_on" required defaultValue=""><option value="" disabled>Select an issue</option>{(projectIssues.data ?? []).filter((candidate) => candidate.id !== i.id && !dependencies.data?.includes(candidate.id)).map((candidate) => <option key={candidate.id} value={candidate.id}>{candidate.identifier} · {candidate.title}</option>)}</select></label>{!(projectIssues.data ?? []).some((candidate) => candidate.id !== i.id && !dependencies.data?.includes(candidate.id)) && <small>No other active issues are available to link.</small>}</Form>}
      </section>
      <IssueRepositoryReferences
        key={"repository-references-" + i.id}
        workspace={workspace}
        session={session}
        url={url}
        editable={workspace.role !== "viewer" && !archived}
      />
      <section className="panel issue-history">
        <h2>Activity</h2>
        {activity.isPending ? <Loading /> : activity.error ? <ErrorNotice error={activity.error} retry={activity.refetch} /> : activity.data.length ? <ol>{activity.data.map((event) => <li key={event.id}><p>{event.summary}</p><small>{new Date(event.created_at).toLocaleString()}</small></li>)}</ol> : <p>No activity yet.</p>}
      </section>
      </>}
    </dialog>
  );
}
function IssueMarkdown({ body }: { body: string }) {
  return <div className="markdown"><Markdown remarkPlugins={[remarkGfm]} skipHtml disallowedElements={["img"]} components={{ a: (props) => <a {...props} target="_blank" rel="noreferrer noopener" /> }}>{body || "No description provided."}</Markdown></div>;
}
type RelatedIssue = Pick<Issue, "id" | "identifier" | "title" | "status">;

function IssueHierarchy({ path, issue, session, editable, onOpenIssue }: {
  path: string;
  issue: Issue;
  session: Context["session"];
  editable: boolean;
  onOpenIssue: (id: string) => void;
}) {
  const [offset, setOffset] = useState(0);
  const [query, setQuery] = useState("");
  const issuePath = path + "/issues/" + issue.id;
  const write = useWrite(session);
  const hierarchy = useRead<{
    parent: RelatedIssue | null;
    parent_unavailable: boolean;
    children: RelatedIssue[];
    has_more: boolean;
  }>(issuePath + "/hierarchy?offset=" + offset, session);
  const candidates = useRead<RelatedIssue[]>(
    path + "/issues?limit=50&sort=updated&q=" + encodeURIComponent(query), session,
  );
  function item(row: RelatedIssue) {
    return (
      <button type="button" className="dependency-link" data-issue-id={row.id} onClick={() => onOpenIssue(row.id)}>
        <small>{row.identifier}</small><span>{row.title}</span><span className="pill">{readable(row.status)}</span>
      </button>
    );
  }
  return (
    <section className="panel issue-dependencies" aria-label="Issue hierarchy">
      <h2>Parent and subtasks</h2>
      {hierarchy.isPending ? <Loading /> : hierarchy.error ? (
        <ErrorNotice error={hierarchy.error} retry={hierarchy.refetch} />
      ) : (
        <>
          <h3>Parent issue</h3>
          {hierarchy.data.parent ? item(hierarchy.data.parent) : (
            <p className="project-empty">{hierarchy.data.parent_unavailable ? "Parent issue unavailable." : "No parent issue."}</p>
          )}
          <h3>Subtasks</h3>
          {hierarchy.data.children.length ? <ul>
            {hierarchy.data.children.map(child => <li key={child.id}>{item(child)}</li>)}
          </ul> : <p className="project-empty">No subtasks on this page.</p>}
          {(offset > 0 || hierarchy.data.has_more) && <nav className="toolbar" aria-label="Subtask pages">
            <button type="button" disabled={!offset} onClick={() => setOffset(value => Math.max(0, value - 25))}>Previous subtasks</button>
            <button type="button" disabled={!hierarchy.data.has_more} onClick={() => setOffset(value => value + 25)}>Next subtasks</button>
          </nav>}
        </>
      )}
      {editable && <>
        <label>Find a parent issue
          <input type="search" maxLength={100} value={query} onChange={event => setQuery(event.target.value)} />
        </label>
        {candidates.error && <ErrorNotice error={candidates.error} retry={candidates.refetch} />}
        <Form key={issue.version + ":" + query} submit="Save parent" reset={false} onSave={data =>
          write(issuePath, "PATCH", { version: issue.version, parent_id: field(data, "parent") || null })
        }>
          <label>Select parent issue
            <select name="parent" aria-label="Select parent issue" defaultValue={issue.parent_id ?? ""}>
              <option value="">No parent</option>
              {issue.parent_id && !candidates.data?.some(row => row.id === issue.parent_id) && (
                <option value={issue.parent_id}>Current parent</option>
              )}
              {(candidates.data ?? []).filter(row => row.id !== issue.id).map(row => (
                <option value={row.id} key={row.id}>{row.identifier} · {row.title}</option>
              ))}
            </select>
          </label>
        </Form>
        <Form submit="Create subtask" onSave={data => write(path + "/issues", "POST", {
          title: field(data, "subtask"), parent_id: issue.id,
        })}>
          <label>Subtask title<input name="subtask" required maxLength={180} /></label>
        </Form>
      </>}
    </section>
  );
}

function Sprints({
  workspace,
  session,
  path,
  readOnly = false,
  onOpenIssue,
}: Context & { path: string; readOnly?: boolean; onOpenIssue: (id: string) => void }) {
  const [params] = useSearchParams();
  const selected = params.get("sprint");
  const url = path + "/sprints",
    q = useRead<Sprint[]>(url, session),
    write = useWrite(session),
    editable = workspace.role !== "viewer" && !readOnly;
  const [startDate, setStartDate] = useState("");
  useEffect(() => {
    if (selected && q.data?.some(sprint => sprint.id === selected)) {
      document.getElementById("sprint-" + selected)?.focus();
    }
  }, [selected, q.data]);
  return (
    <section className="sprint-workspace" aria-label="Sprint planning">
      {editable && (
        <div className="project-surface sprint-create">
          <header><div><span className="eyebrow">PLAN A TIMEBOX</span><h2>Create sprint</h2></div></header>
          <Form
            submit="Create sprint"
            onSave={async (d) => {
              const start = field(d, "start"), end = field(d, "end");
              if (end < start) throw new Error("Sprint end date must be on or after its start date.");
              await write(url, "POST", { name: field(d, "name"), goal: field(d, "goal"), start_date: start, end_date: end });
              setStartDate("");
            }}
          >
            <div className="columns">
              <label>
                Sprint name
                <input name="name" required maxLength={120} />
              </label>
              <label>
                Start date
                <input type="date" name="start" required value={startDate} onChange={(e) => setStartDate(e.target.value)} />
              </label>
              <label>
                End date
                <input type="date" name="end" required min={startDate || undefined} />
              </label>
            </div>
            <label>
              Sprint goal
              <input name="goal" maxLength={2000} />
            </label>
          </Form>
        </div>
      )}
      <section className="project-surface sprint-list-panel">
        <header><div><span className="eyebrow">DELIVERY CYCLES</span><h2>Sprints</h2></div></header>
        {q.isPending ? (
          <Loading />
        ) : q.error ? (
          <ErrorNotice error={q.error} retry={q.refetch} />
        ) : q.data.length ? (
          q.data.map((s) => (
            <SprintCard key={s.id} path={path} session={session} sprint={s} sprints={q.data} editable={editable} write={write} onOpenIssue={onOpenIssue} />
          ))
        ) : (
          <p className="project-empty">No sprints yet. Create a sprint to plan a delivery cycle.</p>
        )}
      </section>
      <BacklogPlanner path={path} session={session} sprints={q.data ?? []} editable={editable} write={write} onOpenIssue={onOpenIssue} />
    </section>
  );
}

function SprintCard({
  path, session, sprint, sprints, editable, write, onOpenIssue,
}: {
  path: string; session: Context["session"]; sprint: Sprint; sprints: Sprint[]; editable: boolean;
  write: ReturnType<typeof useWrite>; onOpenIssue: (id: string) => void;
}) {
  const issues = useRead<Issue[]>(path + "/issues?sprint_id=" + encodeURIComponent(sprint.id) + "&limit=51&sort=position", session);
  const [error, setError] = useState<unknown>(null);
  const changeSprint = async (issue: Issue, nextId: string) => {
    setError(null);
    try { await write(path + "/issues/" + issue.id, "PATCH", { version: issue.version, sprint_id: nextId || null }); }
    catch (reason) { setError(reason); }
  };
  return (
    <article className="sprint-card" id={"sprint-" + sprint.id} tabIndex={-1}>
      <header className="sprint-card-header">
        <div><span className="eyebrow">{sprint.start_date} — {sprint.end_date}</span><h3>{sprint.name}</h3>{sprint.goal && <p>{sprint.goal}</p>}</div>
        <span className={`project-status status-${sprint.status}`}>{readable(sprint.status)}</span>
      </header>
      <SprintProgress path={path} session={session} sprint={sprint} />
      {sprint.status === "active" && <p className="sprint-completion-note">Completing this sprint returns unfinished issues to the backlog.</p>}
      {editable && sprint.status !== "completed" && <Form submit={sprint.status === "active" ? "Complete sprint" : "Start sprint"} onSave={() => write(path + "/sprints/" + sprint.id, "PATCH", { status: sprint.status === "active" ? "completed" : "active" })}><></></Form>}
      <section className="sprint-issue-section" aria-label={sprint.name + " planned issues"}>
        <h4>Planned issues</h4>
        {error != null && <ErrorNotice error={error} />}
        {issues.isPending ? <Loading /> : issues.error ? <ErrorNotice error={issues.error} retry={issues.refetch} /> : issues.data.length ? <ul className="sprint-issue-list">{issues.data.map((issue) => <li key={issue.id}>
          <button className="sprint-issue-open" data-issue-id={issue.id} onClick={() => onOpenIssue(issue.id)}><small>{issue.identifier}</small><span>{issue.title}</span><span className="pill">{readable(issue.status)}</span></button>
          <select aria-label={`Move ${issue.identifier} to sprint`} value={issue.sprint_id ?? ""} disabled={!editable || sprint.status === "completed"} onChange={(e) => void changeSprint(issue, e.target.value)}><option value="">No sprint</option>{sprints.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}</select>
        </li>)}</ul> : <p className="project-empty">No issues assigned to this sprint yet.</p>}
      </section>
    </article>
  );
}

function BacklogPlanner({
  path, session, sprints, editable, write, onOpenIssue,
}: {
  path: string; session: Context["session"]; sprints: Sprint[]; editable: boolean;
  write: ReturnType<typeof useWrite>; onOpenIssue: (id: string) => void;
}) {
  const backlog = useRead<Issue[]>(path + "/issues?status=backlog&limit=51&sort=position", session);
  const [error, setError] = useState<unknown>(null);
  const assign = async (issue: Issue, sprintId: string) => {
    setError(null);
    try { await write(path + "/issues/" + issue.id, "PATCH", { version: issue.version, sprint_id: sprintId || null }); }
    catch (reason) { setError(reason); }
  };
  return <section className="project-surface backlog-planner"><header><div><span className="eyebrow">SPRINT PLANNING</span><h2>Backlog</h2></div><span className="project-status">{backlog.data?.length ?? 0} shown</span></header>
    {error != null && <ErrorNotice error={error} />}
    {backlog.isPending ? <Loading /> : backlog.error ? <ErrorNotice error={backlog.error} retry={backlog.refetch} /> : backlog.data.length ? <ul className="backlog-plan-list">{backlog.data.slice(0, 50).map((issue) => <li key={issue.id}>
      <button className="sprint-issue-open" data-issue-id={issue.id} onClick={() => onOpenIssue(issue.id)}><small>{issue.identifier}</small><span>{issue.title}</span><span className="pill">{issue.priority}</span></button>
      <select aria-label={`Assign ${issue.identifier} to sprint`} value={issue.sprint_id ?? ""} disabled={!editable || !sprints.some((sprint) => sprint.status !== "completed")} onChange={(e) => void assign(issue, e.target.value)}><option value="">No sprint</option>{sprints.filter((sprint) => sprint.status !== "completed").map((sprint) => <option key={sprint.id} value={sprint.id}>{sprint.name}</option>)}</select>
    </li>)}</ul> : <p className="project-empty">Backlog is clear. New backlog issues appear here for planning.</p>}
  </section>;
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
