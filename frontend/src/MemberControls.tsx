import { Form, field } from "./ui";
import { base, useWrite, type Context, type Member } from "./workspaceData";
export function MemberControls({
  workspace,
  session,
  member,
}: Context & { member: Member }) {
  const write = useWrite(session);
  const owner = workspace.role === "owner",
    manager = owner || workspace.role === "admin";
  if (
    !manager ||
    member.role === "owner" ||
    (!owner && member.role === "admin")
  )
    return null;
  const path = base(workspace);
  const roles = owner
    ? ["admin", "developer", "qa", "viewer"]
    : ["developer", "qa", "viewer"];
  return (
    <div>
      <Form
        submit={"Save role for " + member.name}
        reset={false}
        onSave={(data) =>
          write(path + "/members/" + member.id, "PATCH", {
            role: field(data, "role"),
          })
        }
      >
        <label>
          Role for {member.name}
          <select name="role" defaultValue={member.role}>
            {roles.map((role) => (
              <option key={role}>{role}</option>
            ))}
          </select>
        </label>
      </Form>
      <Form
        submit={"Remove " + member.name}
        onSave={async () => {
          if (window.confirm("Remove " + member.name + " from this workspace?"))
            await write(path + "/members/" + member.id, "DELETE");
        }}
      >
        <span>Removing access takes effect on subsequent requests.</span>
      </Form>
      {owner && (
        <Form
          submit={"Transfer ownership to " + member.name}
          onSave={async () => {
            if (
              window.confirm(
                "Make " +
                  member.name +
                  " the owner? Your role will become admin.",
              )
            )
              await write(path + "/ownership/" + member.id, "POST");
          }}
        >
          <span>Transfer ownership</span>
        </Form>
      )}
    </div>
  );
}
