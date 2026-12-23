import { Link, useSearchParams } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { base, type Context, useRead } from "./workspaceData";
import { ErrorNotice, Heading, Loading } from "./ui";
import "./styles/my-work.css";

interface AssignedIssue {
  id: string;
  project_id: string;
  project_name: string;
  identifier: string;
  title: string;
  status: string;
  priority: string;
  due_date: string | null;
}

const pageSize = 25;

export default function MyWork({ workspace, session }: Context) {
  const [params, setParams] = useSearchParams();
  const selected = params.get("status");
  const status = selected === "done" || selected === "cancelled" ? selected : "";
  const requestedPage = Number(params.get("page"));
  const page = Number.isSafeInteger(requestedPage) && requestedPage > 0 ? requestedPage : 1;
  const query = new URLSearchParams({
    offset: String((page - 1) * pageSize),
    limit: String(pageSize + 1),
  });
  if (status) query.set("status", status);
  const issues = useRead<AssignedIssue[]>(base(workspace) + "/my-work?" + query, session);
  const rows = issues.data?.slice(0, pageSize) ?? [];

  function navigate(nextStatus: string, nextPage: number) {
    const next = new URLSearchParams();
    if (nextStatus) next.set("status", nextStatus);
    if (nextPage > 1) next.set("page", String(nextPage));
    setParams(next);
  }

  return (
    <section className="my-work">
      <Heading section={workspace.name} title="My work" />
      <section className="panel my-work-panel" aria-label="Assigned issues">
        <header className="my-work-controls">
          <h2>Assigned to you</h2>
          <label>
            Status
            <select value={status} onChange={(event) => navigate(event.target.value, 1)}>
              <option value="">Open</option>
              <option value="done">Completed</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </label>
        </header>
        {issues.isPending ? <Loading /> : issues.error ? (
          <ErrorNotice error={issues.error} retry={issues.refetch} />
        ) : rows.length ? (
          <ul className="my-work-list">
            {rows.map((issue) => (
              <li key={issue.id}>
                <Link to={`/projects/${issue.project_id}?tab=Issues&issue=${issue.id}`}>
                  <span className="my-work-title">
                    <small>{issue.project_name} · {issue.identifier}</small>
                    <strong>{issue.title}</strong>
                  </span>
                  <span className="my-work-meta">
                    <span className="pill">{issue.status.replaceAll("_", " ")}</span>
                    <span className={`pill priority-${issue.priority}`}>{issue.priority}</span>
                    {issue.due_date && <time dateTime={issue.due_date}>Due {issue.due_date}</time>}
                  </span>
                  <ArrowUpRight size={16} aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="caption">No {status === "done" ? "completed" : status || "open"} assignments on this page.</p>
        )}
        {issues.data && (page > 1 || issues.data.length > pageSize) && (
          <nav className="toolbar" aria-label="Assigned issue pages">
            <button disabled={page === 1} onClick={() => navigate(status, page - 1)}>Previous page</button>
            <span role="status">Page {page}</span>
            <button disabled={issues.data.length <= pageSize} onClick={() => navigate(status, page + 1)}>Next page</button>
          </nav>
        )}
      </section>
    </section>
  );
}
