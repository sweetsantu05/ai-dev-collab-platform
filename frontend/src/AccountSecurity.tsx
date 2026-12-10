import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { request, json, type Session } from "./api";
import { Form, Loading, ErrorNotice } from "./ui";
interface LoginSession {
  id: string;
  expires: number;
  current: boolean;
}
export function AccountSecurity({ session }: { session: Session }) {
  const cache = useQueryClient();
  const key = [session.user.id, "/auth/sessions"];
  const sessions = useQuery({
    queryKey: key,
    queryFn: ({ signal }) =>
      request<LoginSession[]>(
        "/auth/sessions",
        { signal },
        session.access_token,
      ),
  });
  const revoke = useMutation({
    mutationFn: async (row: LoginSession) => {
      await request(
        "/auth/sessions/" + row.id,
        json("DELETE"),
        session.access_token,
      );
      if (row.current) window.location.assign("/login");
    },
    onSuccess: () => cache.invalidateQueries({ queryKey: key }),
  });
  return (
    <>
      <section className="panel slim">
        <h2>Password</h2>
        <p>
          Changing your password signs out every session, including this
          browser.
        </p>
        <Form
          submit="Change password"
          onSave={async (data) => {
            const password = String(data.get("new_password"));
            if (password !== String(data.get("confirm_password")))
              throw new Error("New passwords must match");
            await request(
              "/auth/password/change",
              json("POST", {
                old_password: String(data.get("old_password")),
                new_password: password,
              }),
              session.access_token,
            );
            window.location.assign("/login");
          }}
        >
          <label>
            Current password
            <input
              name="old_password"
              type="password"
              required
              maxLength={256}
              autoComplete="current-password"
            />
          </label>
          <label>
            New password
            <input
              name="new_password"
              type="password"
              required
              minLength={12}
              maxLength={256}
              autoComplete="new-password"
            />
          </label>
          <label>
            Confirm new password
            <input
              name="confirm_password"
              type="password"
              required
              minLength={12}
              maxLength={256}
              autoComplete="new-password"
            />
          </label>
        </Form>
      </section>
      <section className="panel slim">
        <h2>Active sessions</h2>
        <p>Revoke a session to prevent further access from that login.</p>
        {sessions.isPending ? (
          <Loading />
        ) : sessions.error ? (
          <ErrorNotice error={sessions.error} retry={sessions.refetch} />
        ) : sessions.data.length === 0 ? (
          <p>No active sessions.</p>
        ) : (
          sessions.data.map((row) => (
            <div className="row" key={row.id}>
              <div>
                <b>{row.current ? "This browser" : "Another login"}</b>
                <small>
                  Expires {new Date(row.expires * 1000).toLocaleString()}
                </small>
              </div>
              <button
                disabled={revoke.isPending}
                onClick={() => {
                  if (
                    window.confirm(
                      row.current
                        ? "Sign out this browser?"
                        : "Revoke this login session?",
                    )
                  )
                    revoke.mutate(row);
                }}
              >
                {row.current ? "Sign out this browser" : "Revoke session"}
              </button>
            </div>
          ))
        )}
        {revoke.error && <ErrorNotice error={revoke.error} />}
      </section>
    </>
  );
}
