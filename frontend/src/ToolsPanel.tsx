import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { request, json } from "./api";
import { Form, field, ErrorNotice, Loading } from "./ui";

interface Preview {
  preview_id: string;
  project: string;
  issue: { title: string; description: string };
  expires: number;
}
interface AgentResult {
  provider: string;
  tool: string;
  result: Partial<Preview> & {
    sources?: { id: string; title: string }[];
    name?: string;
    title?: string;
  };
}
export interface ReviewIssueDraft {
  id: string;
  title: string;
  description: string;
}
export function ToolsPanel({ path, token, reviewDraft }: { path: string; token: string; reviewDraft?: ReviewIssueDraft | null }) {
  const root = path.replace(/\/intel$/, "");
  const details = useRef<HTMLDetailsElement>(null);
  const openedDraft = useRef<string | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [agentResult, setAgentResult] = useState<AgentResult | null>(null);
  const [agentBusy, setAgentBusy] = useState(false);
  const [created, setCreated] = useState<{
    id: string;
    identifier: string;
    project_id: string;
  } | null>(null);
  const capability = useQuery({
    queryKey: [path, token, "tool-capability"],
    queryFn: () => request<{ can_draft: boolean }>(path + "/tools", {}, token),
  });
  const projects = useQuery({
    queryKey: [root, token, "tool-projects"],
    queryFn: () =>
      request<{ id: string; name: string; status: string }[]>(
        root + "/projects",
        {},
        token,
      ),
  });
  useEffect(() => {
    if (!reviewDraft) {
      openedDraft.current = null;
      return;
    }
    if (!projects.data || !capability.data?.can_draft || openedDraft.current === reviewDraft.id) return;
    openedDraft.current = reviewDraft.id;
    details.current?.setAttribute("open", "");
    details.current?.scrollIntoView({ block: "start" });
    details.current?.querySelector<HTMLInputElement>('input[name="title"]')?.focus();
    setPreview(null);
    setCreated(null);
  }, [reviewDraft, projects.data, capability.data?.can_draft]);
  const confirm = useMutation({
    mutationFn: () =>
      request<{ id: string; identifier: string; project_id: string }>(
        path + "/tools/previews/" + preview!.preview_id + "/confirm",
        json("POST", { confirmed: true }),
        token,
      ),
    onSuccess: setCreated,
  });
  return (
    <details className="panel" ref={details}>
      <summary>Controlled issue drafting tool</summary>
      <p>
        Drafting creates a preview. The application creates an issue only after
        your explicit confirmation.
      </p>
      {capability.isPending || projects.isPending ? (
        <Loading />
      ) : capability.error || projects.error ? (
        <ErrorNotice error={capability.error ?? projects.error} />
      ) : !capability.data.can_draft ? (
        <p>
          Your role permits read-only access. Issue drafting requires workspace
          write permission.
        </p>
      ) : (
        <Form
          key={reviewDraft?.id ?? "manual"}
          submit="Preview issue"
          reset={false}
          successMessage="Private preview ready."
          onSave={async (data) => {
            const result = await request<Preview>(
              path + "/tools/invoke",
              json("POST", {
                name: "draft_issue",
                project_id: field(data, "project"),
                issue: {
                  title: field(data, "title"),
                  description: field(data, "description"),
                },
              }),
              token,
            );
            confirm.reset();
            setPreview(result);
            setCreated(null);
          }}
        >
          <label>
            Draft project
            <select name="project" required>
              <option value="">Choose a project</option>
              {projects.data
                .filter((p) => p.status !== "archived")
                .map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                  </option>
                ))}
            </select>
          </label>
          <label>
            Draft issue title
            <input name="title" required maxLength={180} defaultValue={reviewDraft?.title ?? ""} />
          </label>
          <label>
            Draft issue description
            <textarea name="description" maxLength={20000} defaultValue={reviewDraft?.description ?? ""} />
          </label>
        </Form>
      )}
      {projects.data && (
        <section aria-label="One step agent assistance">
          <h3>One step assistance</h3>
          <p>Choose a project when needed. The provider proposes one tool; issue drafts still require your confirmation.</p>
          <Form
            submit={agentBusy ? "Preparing authorized tool result…" : "Run one controlled tool"}
            reset={false}
            successMessage="Tool result ready."
            onSave={async (data) => {
              setAgentResult(null);
              setAgentBusy(true);
              try {
                const result = await request<AgentResult>(
                  path + "/agents/invoke",
                  json("POST", {
                    task: field(data, "agent_task"),
                    project_id: field(data, "agent_project") || null,
                    allow_external: data.get("agent_external") === "on",
                  }),
                  token,
                );
                setAgentResult(result);
                if (result.tool === "draft_issue" && result.result.preview_id) {
                  confirm.reset();
                  setPreview(result.result as Preview);
                  setCreated(null);
                } else {
                  setPreview(null);
                }
              } finally {
                setAgentBusy(false);
              }
            }}
          >
            <label>
              Task
              <input name="agent_task" required minLength={2} maxLength={300} placeholder="Search deployment guidance" />
            </label>
            <label>
              Project context
              <select name="agent_project" defaultValue="">
                <option value="">Workspace search</option>
                {projects.data.map((project) => (
                  <option key={project.id} value={project.id}>{project.name}</option>
                ))}
              </select>
            </label>
            <label>
              <input type="checkbox" name="agent_external" />
              Allow this task to be sent to the configured external provider
            </label>
          </Form>
          {agentBusy && <p role="status">Preparing one authorized tool result…</p>}
          {agentResult && (
            <div role="status">
              <p>{agentResult.provider} proposed {agentResult.tool.replaceAll("_", " ")}.</p>
              {agentResult.result.sources && (
                agentResult.result.sources.length
                  ? <ul>{agentResult.result.sources.map((source) => <li key={source.id}>{source.title}</li>)}</ul>
                  : <p>No matching sources in the selected context.</p>
              )}
              {agentResult.result.name && <p>{agentResult.result.name}</p>}
              {agentResult.result.title && <p>{agentResult.result.title}</p>}
            </div>
          )}
        </section>
      )}
      {preview && !created && (
        <section aria-label="Issue draft preview">
          <h3>{preview.issue.title}</h3>
          <p>{preview.project}</p>
          <p style={{ whiteSpace: "pre-wrap" }}>{preview.issue.description}</p>
          <small>
            Expires {new Date(preview.expires * 1000).toLocaleString()}
          </small>
          <button disabled={confirm.isPending} onClick={() => confirm.mutate()}>
            Confirm and create issue
          </button>
          <button disabled={confirm.isPending} onClick={() => setPreview(null)}>
            Discard preview
          </button>
        </section>
      )}
      {created && (
        <p role="status">
          Created{" "}
          <Link to={"/projects/" + created.project_id + "?issue=" + created.id}>
            {created.identifier}
          </Link>
        </p>
      )}
      {confirm.error && <ErrorNotice error={confirm.error} />}
    </details>
  );
}
