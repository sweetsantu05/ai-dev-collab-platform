export interface User {
  id: string;
  name: string;
  email: string;
  verified: boolean;
}
export interface Session {
  access_token: string;
  user: User;
}
export interface Workspace {
  id: string;
  name: string;
  role: string;
}
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
type SessionListener = (session: Session | null) => void;
let listener: SessionListener | undefined;
export function listenSession(callback: SessionListener) {
  listener = callback;
  return () => {
    listener = undefined;
  };
}
let pending: Promise<Session> | undefined;
let generation = 0;
export function cancelRefresh() {
  generation++;
  pending = undefined;
}
export function refresh() {
  const current = generation;
  if (!pending)
    pending = raw<Session>("/auth/refresh", { method: "POST" })
      .then((session) => {
        if (current === generation) listener?.(session);
        return session;
      })
      .catch((error) => {
        if (
          current === generation &&
          error instanceof ApiError &&
          error.status === 401
        )
          listener?.(null);
        throw error;
      })
      .finally(() => {
        if (current === generation) pending = undefined;
      });
  return pending;
}
async function raw<T>(
  path: string,
  options: RequestInit = {},
  token?: string,
  read?: (response: Response) => Promise<T>,
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("X-Requested-With", "DevCollab");
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", "Bearer " + token);
  const response = await fetch("/api/v1" + path, {
    ...options,
    headers,
    credentials: "include",
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const detail = data.detail ?? data.error?.message ?? data.message;
    const reason = Array.isArray(detail)
      ? detail.map((item) => item.msg).join("; ")
      : typeof detail === "string"
        ? detail
        : "Request failed (" + response.status + ")";
    throw new ApiError(response.status, reason);
  }
  return response.status === 204
    ? (undefined as T)
    : read ? await read(response) : ((await response.json()) as T);
}
export async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string,
  read?: (response: Response) => Promise<T>,
): Promise<T> {
  try {
    return await raw<T>(path, options, token, read);
  } catch (error) {
    if (
      !token ||
      !(error instanceof ApiError) ||
      error.status !== 401 ||
      path.startsWith("/auth/logout")
    )
      throw error;
    const session = await refresh();
    return raw<T>(path, options, session.access_token, read);
  }
}
export function json(method: string, body?: unknown): RequestInit {
  return {
    method,
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  };
}

// Keep streaming bodies intact while retaining the shared refresh boundary.
export async function streamRequest(
  path: string,
  body: unknown,
  token: string,
  signal: AbortSignal,
): Promise<Response> {
  const send = (access: string) =>
    fetch("/api/v1" + path, {
      method: "POST",
      credentials: "include",
      signal,
      headers: {
        Authorization: "Bearer " + access,
        "Content-Type": "application/json",
        "X-Requested-With": "DevCollab",
      },
      body: JSON.stringify(body),
    });
  let response = await send(token);
  if (response.status === 401) {
    const session = await refresh();
    response = await send(session.access_token);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new ApiError(
      response.status,
      typeof data.detail === "string" ? data.detail : "Generation unavailable",
    );
  }
  return response;
}
