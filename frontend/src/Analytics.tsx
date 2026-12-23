import { useSearchParams } from "react-router-dom";
import { request } from "./api";
import { ErrorNotice, field, Form, Heading, Loading } from "./ui";
import { base, type Context, useRead } from "./workspaceData";
import "./styles/analytics.css";

type Counts = Record<string, number>;
interface Metrics {
  start: string;
  end: string;
  issue_states: Counts;
  overdue: number;
  completed: number;
  lead_time_hours: number | null;
  lead_time_samples: number;
  completion: { day: string; count: number }[];
  workload: { id: string; name: string; count: number }[];
  workload_limited: boolean;
  sprints: {
    id: string; name: string; project: string; status: string;
    issues: number; done: number; estimate: number; done_estimate: number;
  }[];
  sprints_limited: boolean;
  history: {
    completions: { day: string; count: number }[];
    cycle_time_hours: number | null;
    cycle_time_samples: number;
    sprint_snapshots: { id: number; name: string; completed_at: string; issues: number; done: number; estimate: number; done_estimate: number }[];
    sprint_snapshots_limited: boolean;
    finding_changes: Counts | null;
  };
  intelligence: {
    review_states: Counts;
    finding_severity: Counts;
    finding_resolution: Counts;
    finding_sample_limit_reached: boolean;
    assistant_states: Counts;
    repository_deliveries: Counts;
    connected_repositories: number;
  } | null;
}

function Breakdown({ title, values }: { title: string; values: Counts }) {
  const rows = Object.entries(values).sort(([left], [right]) => left.localeCompare(right));
  return (
    <section className="panel analytics-breakdown">
      <h2>{title}</h2>
      {rows.length ? (
        <dl>{rows.map(([label, count]) => (
          <div key={label}><dt>{label.replaceAll("_", " ")}</dt><dd>{count}</dd></div>
        ))}</dl>
      ) : <p className="caption">No records for this view.</p>}
    </section>
  );
}

export default function Analytics({ workspace, session }: Context) {
  const [params, setParams] = useSearchParams();
  const path = base(workspace);
  const projectId = params.get("project_id") ?? "";
  const projects = useRead<{ id: string; name: string; status: string }[]>(path + "/projects", session);
  const query = useRead<Metrics>(path + "/analytics?" + params, session);
  const data = query.data;
  const intelligence = data?.intelligence;
  const peak = Math.max(1, ...(data?.completion.map(day => day.count) ?? []));
  const today = new Date();
  const end = params.get("end") ?? today.toISOString().slice(0, 10);
  today.setUTCDate(today.getUTCDate() - 29);
  const start = params.get("start") ?? today.toISOString().slice(0, 10);

  return (
    <section className="analytics-page">
      <Heading section={workspace.name} title="Engineering analytics" />
      <div className="panel">
        <Form key={params.toString()} submit="Apply filters" reset={false} className="analytics-filters"
          onSave={async values => {
            const next = new URLSearchParams({ start: field(values, "start"), end: field(values, "end") });
            const project = field(values, "project");
            if (project) next.set("project_id", project);
            setParams(next);
          }}>
          <label>Project
            <select name="project" aria-label="Project" defaultValue={projectId}>
              <option value="">All projects</option>
              {projectId && !projects.data?.some(project => project.id === projectId) &&
                <option value={projectId}>Selected project</option>}
              {(projects.data ?? []).filter(project => project.status !== "archived").map(project =>
                <option key={project.id} value={project.id}>{project.name}</option>)}
            </select>
          </label>
          <label>Start date (UTC)<input type="date" name="start" defaultValue={start} required /></label>
          <label>End date (UTC)<input type="date" name="end" defaultValue={end} required /></label>
        </Form>
        {projects.error && <ErrorNotice error={projects.error} retry={projects.refetch} />}
      </div>
      {query.isPending ? <Loading /> : query.error ? (
        <ErrorNotice error={query.error} retry={query.refetch} />
      ) : data && (
        <>
          <section className="panel" aria-label="Issue completion trend">
            <h2>Daily issue completions</h2>
            <p className="caption">{data.start} to {data.end} UTC · {data.completed} completed · {data.overdue} currently overdue</p>
            {data.completed ? <>
              <div className="analytics-bars" aria-hidden="true">
                {data.completion.map(day => <div key={day.day} title={day.day + ": " + day.count}>
                  <span style={{ height: (day.count / peak * 100) + "%" }} />
                </div>)}
              </div>
              <details><summary>Daily totals</summary><dl className="analytics-data">
                {data.completion.map(day => <div key={day.day}><dt>{day.day}</dt><dd>{day.count}</dd></div>)}
              </dl></details>
              <p>{data.lead_time_hours === null
                ? "Mean lead time unavailable for these completions."
                : `Mean lead time: ${data.lead_time_hours.toLocaleString()} hours from creation to completion across ${data.lead_time_samples} ${data.lead_time_samples === 1 ? "issue" : "issues"}.`}
              </p>
            </> : <p>No eligible issues were completed during this period.</p>}
          </section>
          <div className="analytics-grid">
            <Breakdown title="Current issue status" values={data.issue_states} />
            <section className="panel analytics-breakdown">
              <h2>Current assigned work</h2>
              {data.workload.length ? <dl>{data.workload.map(person => (
                <div key={person.id}><dt>{person.name}</dt><dd>{person.count}</dd></div>
              ))}</dl> : <p className="caption">No open assignments to current members.</p>}
              {data.workload_limited && <p className="caption">Showing the first 50 members by open assignments.</p>}
            </section>
          </div>
          <section className="panel">
            <h2>Sprint estimates</h2>
            {data.sprints.length ? <ul className="analytics-sprints">
              {data.sprints.map(sprint => <li key={sprint.id}>
                <div><strong>{sprint.name}</strong><small>{sprint.project} · {sprint.status}</small></div>
                <span>{sprint.done} / {sprint.issues} issues</span>
                <span>{sprint.done_estimate} / {sprint.estimate} points</span>
              </li>)}
            </ul> : <p className="caption">No sprints overlap this period.</p>}
            {data.sprints_limited && <p className="caption">Showing the most recent 50 sprints.</p>}
          </section>
          <section className="panel" aria-label="Recorded engineering history">
            <h2>Recorded engineering history</h2>
            <p className="caption">Events captured since history tracking began. Reopened issues remain in the recorded series.</p>
            {data.history.completions.length ? (
              <details>
                <summary>Completed transitions by day</summary>
                <dl className="analytics-data">{data.history.completions.map(day => (
                  <div key={day.day}><dt>{day.day}</dt><dd>{day.count}</dd></div>
                ))}</dl>
              </details>
            ) : <p>No completion transitions are recorded in this period.</p>}
            <p>{data.history.cycle_time_hours === null
              ? "Cycle time is unavailable until tracked work reaches completion."
              : `Mean cycle time: ${data.history.cycle_time_hours} hours across ${data.history.cycle_time_samples} recorded samples.`}
            </p>
            <h3>Sprint completion snapshots</h3>
            {data.history.sprint_snapshots.length ? (
              <ul className="analytics-sprints">{data.history.sprint_snapshots.map(sprint => (
                <li key={sprint.id}>
                  <div><strong>{sprint.name}</strong><small><time dateTime={sprint.completed_at}>{sprint.completed_at.slice(0,10)} UTC</time></small></div>
                  <span>{sprint.done} / {sprint.issues} issues · {sprint.done_estimate} / {sprint.estimate} points</span>
                </li>
              ))}</ul>
            ) : <p>No sprint completions are recorded in this period.</p>}
            {data.history.sprint_snapshots_limited && <p className="caption">Showing the latest 50 sprint snapshots.</p>}
          </section>
          {data.history.finding_changes && (
            <Breakdown title="Recorded finding status changes" values={data.history.finding_changes} />
          )}
          {intelligence && <>
            <div className="analytics-grid">
              <Breakdown title="Code reviews submitted" values={intelligence.review_states} />
              <Breakdown title="Review finding severity" values={intelligence.finding_severity} />
              <Breakdown title="Current finding resolution" values={intelligence.finding_resolution} />
              <Breakdown title="Assistant requests last updated in period" values={intelligence.assistant_states} />
              <Breakdown title="Repository events from signed webhooks" values={intelligence.repository_deliveries} />
              <Breakdown title="Connected repositories now" values={{ total: intelligence.connected_repositories }} />
            </div>
            {intelligence.finding_sample_limit_reached && <p className="caption">Findings are summarized from the latest 500 completed reviews in the period.</p>}
          </>}
          {(workspace.role === "owner" || workspace.role === "admin") && (
            <section className="panel">
              <h2>Export reports</h2>
              <Form className="analytics-filters" submit="Download report" reset={false} successMessage="Report downloaded." onSave={async values => {
                const dataset = field(values, "dataset");
                const format = field(values, "format");
                const filters = new URLSearchParams(params);
                filters.set("dataset", dataset);
                filters.set("format", format);
                const blob = await request(path + "/reports/export?" + filters, {}, session.access_token, response => response.blob());
                const url = URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url;
                link.download = dataset + "." + format;
                link.click();
                window.setTimeout(() => URL.revokeObjectURL(url), 1000);
              }}>
                <label>Report<select name="dataset" aria-label="Report">
                  <option value="analytics">Issue analytics</option>
                  <option value="issues">Current issues</option>
                  <option value="projects">Current projects</option>
                  <option value="sprints">Sprints in period</option>
                </select></label>
                <label>File type<select name="format" aria-label="File type"><option value="csv">CSV</option><option value="json">JSON</option></select></label>
              </Form>
            </section>
          )}
        </>
      )}
    </section>
  );
}
