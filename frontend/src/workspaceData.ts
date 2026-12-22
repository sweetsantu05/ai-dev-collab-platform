import { useQuery, useQueryClient } from "@tanstack/react-query";
import { json, request, type Session, type Workspace } from "./api";

export type Context = { workspace: Workspace; session: Session };
export type Member = { id: string; name: string; email: string; role: string };

export function base(workspace: Workspace) {
  return "/workspaces/" + workspace.id;
}

export function useRead<T>(path: string, session: Session) {
  return useQuery({
    queryKey: [session.user.id, path],
    queryFn: ({ signal }) => request<T>(path, { signal }, session.access_token),
  });
}

export function useWrite(session: Session) {
  const cache = useQueryClient();
  return async function (path: string, method: string, data?: unknown) {
    await request(path, json(method, data), session.access_token);
    await cache.invalidateQueries({ queryKey: [session.user.id] });
  };
}
