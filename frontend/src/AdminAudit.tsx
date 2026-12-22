import { useState } from "react";
import { base, type Context, useRead } from "./workspaceData";
import { ErrorNotice, Heading, Loading } from "./ui";
import "./styles/analytics.css";

interface AuditPage {
  next_before: number | null;
  items: { id: number; kind: string; summary: string; created_at: string; actor: string | null }[];
}

export default function AdminAudit({ workspace, session }: Context) {
  const [category, setCategory] = useState("all");
  const [cursors, setCursors] = useState<number[]>([]);
  const before = cursors.at(-1);
  const params = new URLSearchParams({ category });
  if (before != null) params.set("before", String(before));
  const path = base(workspace) + "/admin";
  const audit = useRead<AuditPage>(path + "/audit?" + params, session);
  const metrics = useRead<{ indexing: Record<string, number>; reviews: Record<string, number> }>(
    path + "/diagnostics", session,
  );
  return (
    <section className="analytics-page">
      <Heading section={workspace.name} title="Workspace audit" />
      <section className="panel" aria-label="Authorized workspace events">
        <h2>Activity records</h2>
        <label>Event family
          <select aria-label="Event family" value={category} onChange={event => {
            setCategory(event.target.value);
            setCursors([]);
          }}>
            <option value="all">All events</option>
            {["membership", "invitation", "issue", "sprint", "repository", "review", "message", "channel"].map(value =>
              <option value={value} key={value}>{value}</option>)}
          </select>
        </label>
        {audit.isPending ? <Loading /> : audit.error ? (
          <ErrorNotice error={audit.error} retry={audit.refetch} />
        ) : audit.data.items.length ? <ul className="analytics-sprints">
          {audit.data.items.map(event => (
            <li key={event.id}>
              <div><strong>{event.summary}</strong><small>{event.kind.replaceAll(".", " ").replaceAll("_", " ")} · {event.actor ?? "System"}</small></div>
              <time dateTime={event.created_at}>{new Date(event.created_at).toLocaleString()}</time>
            </li>
          ))}
        </ul> : <p className="caption">No visible events match this filter.</p>}
        {audit.data && (before != null || audit.data.next_before != null) && (
          <nav className="toolbar" aria-label="Audit event pages">
            <button disabled={before == null} onClick={() => setCursors(values => values.slice(0, -1))}>Newer</button>
            <button disabled={audit.data.next_before == null} onClick={() => {
              const next = audit.data?.next_before;
              if (next != null) setCursors(values => [...values, next]);
            }}>Older</button>
          </nav>
        )}
      </section>
      <section className="panel analytics-breakdown" aria-label="Workspace job diagnostics">
        <h2>Background jobs</h2>
        {metrics.isPending ? <Loading /> : metrics.error ? (
          <ErrorNotice error={metrics.error} retry={metrics.refetch} />
        ) : Object.values(metrics.data).some(states => Object.keys(states).length) ? (
          <dl>{Object.entries(metrics.data).flatMap(([family, statuses]) =>
            Object.entries(statuses).sort().map(([status, count]) =>
              <div key={family + status}><dt>{family} · {status}</dt><dd>{count}</dd></div>))}</dl>
        ) : <p className="caption">No indexing or review jobs in this workspace.</p>}
      </section>
    </section>
  );
}
