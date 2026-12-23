import { Form, field } from "./ui";
import { useWrite, type Context } from "./workspaceData";
export interface Project {
  id: string;
  name: string;
  key: string;
  description: string;
  status: string;
  owner_id: string;
  start_date: string | null;
  target_date: string | null;
}
export function ProjectSettings({
  workspace,
  session,
  path,
  project,
}: Context & { path: string; project: Project }) {
  const write = useWrite(session);
  if (workspace.role === "viewer" || project.status === "archived")
    return (
      <p>
        {project.status === "archived"
          ? "Archived project. Changes are disabled."
          : project.description}
      </p>
    );
  const mayArchive =
    project.owner_id === session.user.id ||
    ["owner", "admin"].includes(workspace.role);
  return (
    <details className="panel">
      <summary>Project settings</summary>
      <Form
        submit="Save project"
        reset={false}
        onSave={(d) =>
          write(path, "PATCH", {
            name: field(d, "name"),
            description: field(d, "description"),
            status: field(d, "status"),
            start_date: field(d, "start_date") || null,
            target_date: field(d, "target_date") || null,
          })
        }
      >
        <label>
          Project name
          <input
            name="name"
            required
            maxLength={100}
            defaultValue={project.name}
          />
        </label>
        <label>
          Project description
          <textarea
            name="description"
            maxLength={20000}
            defaultValue={project.description}
          />
        </label>
        <label>
          Project status
          <select name="status" defaultValue={project.status}>
            {["active", "planned", "on_hold", "completed"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Start date
          <input
            name="start_date"
            type="date"
            defaultValue={project.start_date ?? ""}
          />
        </label>
        <label>
          Target date
          <input
            name="target_date"
            type="date"
            defaultValue={project.target_date ?? ""}
          />
        </label>
      </Form>
      {mayArchive && (
        <Form
          submit="Archive project"
          onSave={async () => {
            if (
              window.confirm(
                "Archive this project? All contained issues become read-only.",
              )
            )
              await write(path, "PATCH", { status: "archived" });
          }}
        >
          <p>
            Archived projects keep their issues and history. This action makes
            the project read-only.
          </p>
        </Form>
      )}
    </details>
  );
}
