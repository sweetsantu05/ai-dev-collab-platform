import { useState } from "react";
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
    [search, setSearch] = useState("");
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
      </div>
      {q.isPending ? (
        <Loading />
      ) : q.error ? (
        <ErrorNotice error={q.error} retry={q.refetch} />
      ) : (
        <div className="project-grid">
          {q.data
            .filter((p) => p.name.toLowerCase().includes(search.toLowerCase()))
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
                  {p.status}
                  <ArrowUpRight size={16} />
                </footer>
              </Link>
            ))}
          {!q.data.some((p) =>
            p.name.toLowerCase().includes(search.toLowerCase()),
          ) && <p>{search ? "No matching projects." : "No projects yet."}</p>}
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
      <Heading section={q.data.key} title={q.data.name} />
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
  const tab = params.get("tab") ?? "Board",
    selected = params.get("issue");
  const [adding, setAdding] = useState(false),
    [search, setSearch] = useState(""),
    [priority, setPriority] = useState(""),
    [mine, setMine] = useState(false),
    [kind, setKind] = useState(""),
    [label, setLabel] = useState(""),
    [assignee, setAssignee] = useState(""),
    [moving, setMoving] = useState(false),
    [moveError, setMoveError] = useState<unknown>(null);
  const [pageState, setPageState] = useState({ signature: "", offset: 0 });
  const filters = new URLSearchParams({ limit: "51", sort: "position" });
  if (search) filters.set("q", search);
  if (priority) filters.set("priority", priority);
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
  if (selected)
    return (
      <IssueDetail
        {...{ workspace, session, path }}
        id={selected}
        members={members.data ?? []}
        sprints={sprints.data ?? []}
        archived={archived}
        close={() => setParams({ tab })}
      />
    );
  const open = (id: string) => setParams({ tab, issue: id });
  return (
    <>
      <div className="toolbar">
        <nav className="tabs" aria-label="Project views">
          {["Board", "Issues", "Backlog", "Sprints"].map((t) => (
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
    </>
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
    write = useWrite(session);
  if (q.isPending) return <Loading />;
  if (q.error) return <ErrorNotice error={q.error} retry={q.refetch} />;
  const i = q.data;
  return (
    <>
      <button className="ghost" onClick={close}>
        ← Back to project
      </button>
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
                close();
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
    </>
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
