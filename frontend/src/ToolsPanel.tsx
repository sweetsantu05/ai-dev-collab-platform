import { useState } from "react";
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
export function ToolsPanel({ path, token }: { path: string; token: string }) {
  const root = path.replace(/\/intel$/, "");
  const [preview, setPreview] = useState<Preview | null>(null);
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
    <details className="panel">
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
          submit="Preview issue"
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
            <input name="title" required maxLength={180} />
          </label>
          <label>
            Draft issue description
            <textarea name="description" maxLength={20000} />
          </label>
        </Form>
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
