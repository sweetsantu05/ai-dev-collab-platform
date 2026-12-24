import {
  Component,
  lazy,
  Suspense,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { Activity } from "lucide-react";
import { Auth } from "./Auth";
const Landing = lazy(() => import("./Landing"));
const WorkspaceShell = lazy(() =>
  import("./WorkspaceShell").then((m) => ({ default: m.WorkspaceShell })),
);
import { useAppearance } from "./Appearance";
import { Recovery } from "./Recovery";
import {
  cancelRefresh,
  json,
  listenSession,
  refresh,
  request,
  type Session,
  type Workspace,
} from "./api";
import { useRead } from "./workspaceData";
const Account = lazy(() => import("./Workspace").then(m => ({ default: m.Account })));
const Onboarding = lazy(() => import("./Workspace").then(m => ({ default: m.Onboarding })));
const Team = lazy(() => import("./Workspace").then(m => ({ default: m.Team })));
const Dashboard = lazy(() =>
  import("./Dashboard").then((m) => ({ default: m.Dashboard })),
);
const GuidedOnboarding = lazy(() =>
  import("./GuidedOnboarding").then((m) => ({
    default: m.GuidedOnboarding,
  })),
);
const Projects = lazy(() =>
  import("./Projects").then((m) => ({ default: m.Projects })),
);
const MyWork = lazy(() => import("./MyWork"));
const Analytics = lazy(() => import("./Analytics"));
const AdminAudit = lazy(() => import("./AdminAudit"));
const ProjectPage = lazy(() =>
  import("./Projects").then((m) => ({ default: m.ProjectPage })),
);
import { ErrorNotice, Loading, WorkspacePending } from "./ui";
const IntelPanel = lazy(() =>
  import("./IntelPanel").then((m) => ({ default: m.IntelPanel })),
);
const CollaborationPanel = lazy(() =>
  import("./CollaborationPanel").then((m) => ({
    default: m.CollaborationPanel,
  })),
);
const GitHubPanel = lazy(() =>
  import("./GitHubPanel").then((m) => ({ default: m.GitHubPanel })),
);
export class Boundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <main className="panel">
        <h1>Unable to display this page</h1>
        <button onClick={() => window.location.assign("/")}>Return home</button>
      </main>
    ) : (
      this.props.children
    );
  }
}
function InitialLoading() {
  return (
    <main id="main" className="initial-loading" tabIndex={-1}>
      <h1>Opening DevCollab</h1>
      <Loading />
    </main>
  );
}
export function App() {
  const location = useLocation();
  const hadSession = useRef(false);
  const [expired, setExpired] = useState(false);
  const acceptSession = (value: Session) => {
    hadSession.current = true;
    setExpired(false);
    setSession(value);
  };
  const [session, setSession] = useState<Session | null>(null),
    [ready, setReady] = useState(false),
    [bootError, setBootError] = useState<unknown>(null);
  const cache = useQueryClient();
  useEffect(() => {
    const stop = listenSession((value) => {
      if (!value) {
        cache.clear();
        if (hadSession.current) setExpired(true);
        hadSession.current = false;
      } else {
        hadSession.current = true;
        setExpired(false);
      }
      setSession(value);
    });
    void refresh()
      .catch((e) => {
        if (e.status !== 401 && e.status !== 403) setBootError(e);
      })
      .finally(() => setReady(true));
    return stop;
  }, [cache]);
  const { preferences, update } = useAppearance();
  const theme = preferences.theme;
  const setTheme = (theme: "light" | "dark") => update({ theme });
  // Marketing contains public captures only. It can render while the existing
  // cookie refresh runs; private routes still wait for verified session state.
  if (location.pathname === "/" && !session)
    return (
      <Suspense fallback={<InitialLoading />}>
        <Landing />
      </Suspense>
    );
  if (!ready) return <InitialLoading />;
  if (
    ["/forgot-password", "/reset-password", "/verify-email"].includes(
      location.pathname,
    )
  )
    return <Recovery key={location.pathname} />;
  if (!session)
    return (
      <>
        {expired && (
          <div role="status" className="session-notice">
            Your session ended. Sign in to continue.
          </div>
        )}
        {bootError != null && (
          <ErrorNotice
            error={bootError}
            retry={() => window.location.reload()}
          />
        )}
        <Routes>
          <Route
            path="/"
            element={
              <Suspense fallback={<InitialLoading />}>
                <Landing />
              </Suspense>
            }
          />
          <Route path="/login" element={<Auth onSession={acceptSession} />} />
          <Route
            path="/register"
            element={<Auth onSession={acceptSession} />}
          />
          <Route path="*" element={<Navigate replace to="/login" />} />
        </Routes>
      </>
    );
  return (
    <Suspense fallback={<InitialLoading />}>
      <Shell
        session={session}
        signout={async () => {
          await request("/auth/logout", json("POST"), session.access_token);
          cancelRefresh();
          hadSession.current = false;
          setExpired(false);
          cache.clear();
          setSession(null);
        }}
        theme={theme}
        toggleTheme={() => setTheme(theme === "dark" ? "light" : "dark")}
      />
    </Suspense>
  );
}
function Shell({
  session,
  signout,
  theme,
  toggleTheme,
}: {
  session: Session;
  signout: () => Promise<void>;
  theme: string;
  toggleTheme: () => void;
}) {
  const navigate = useNavigate();
  const q = useRead<Workspace[]>("/workspaces", session),
    [chosen, setChosen] = useState(
      () => localStorage.getItem("devcollab-workspace") ?? "",
    ),
    [error, setError] = useState<unknown>(null);
  const workspace = q.data?.find((w) => w.id === chosen) ?? q.data?.[0];
  const ctx = workspace ? { workspace, session } : null;
  const panel = workspace
    ? { workspaceId: workspace.id, accessToken: session.access_token }
    : null;
  const switchWorkspace = (id: string) => {
    setChosen(id);
    localStorage.setItem("devcollab-workspace", id);
    navigate("/overview");
  };
  return (
    <WorkspaceShell
      session={session}
      workspace={workspace}
      workspaces={q.data ?? []}
      onSwitch={switchWorkspace}
      signout={async () => {
        try {
          await signout();
        } catch (e) {
          setError(e);
        }
      }}
      theme={theme}
      toggleTheme={toggleTheme}
    >
      <main id="main" tabIndex={-1} key={workspace?.id ?? "setup"}>
        {error != null && <ErrorNotice error={error} />}
        {q.isPending ? (
          <WorkspacePending message="Loading workspaces…" />
        ) : q.error ? (
          <section className="workspace-load-error">
            <h1>Unable to load workspaces</h1>
            <ErrorNotice error={q.error} retry={q.refetch} />
          </section>
        ) : (
          <Suspense fallback={<WorkspacePending message="Loading page…" />}>
            <Routes>
              <Route
                path="/workspaces"
                element={
                  <Onboarding
                    session={session}
                    workspaces={q.data ?? []}
                    activeWorkspace={workspace ?? null}
                    onSwitch={switchWorkspace}
                  />
                }
              />
              <Route path="/account" element={<Account session={session} />} />
              {ctx && panel ? (
                <>
                  <Route path="/overview" element={<Dashboard {...ctx} />} />
                  <Route path="/my-work" element={<MyWork {...ctx} />} />
                  <Route path="/analytics" element={<Analytics {...ctx} />} />
                  <Route path="/audit" element={
                    ["owner", "admin"].includes(ctx.workspace.role)
                      ? <AdminAudit {...ctx} />
                      : <section className="panel"><h1>Access restricted</h1><p>Workspace owners and admins can view audit records.</p><Link to="/overview">Return to overview</Link></section>
                  } />
                  <Route
                    path="/onboarding"
                    element={<GuidedOnboarding {...ctx} />}
                  />
                  <Route path="/projects" element={<Projects {...ctx} />} />
                  <Route
                    path="/projects/:id"
                    element={<ProjectPage {...ctx} />}
                  />
                  <Route path="/team" element={<Team {...ctx} />} />
                  <Route
                    path="/intelligence/*"
                    element={<IntelPanel {...panel} />}
                  />
                  <Route
                    path="/repositories/*"
                    element={<GitHubPanel {...panel} />}
                  />
                  <Route
                    path="/collaboration/*"
                    element={<CollaborationPanel {...panel} />}
                  />
                </>
              ) : null}
              {["/", "/login", "/register"].map((p) => (
                <Route
                  path={p}
                  key={p}
                  element={
                    <Navigate to={ctx ? "/overview" : "/workspaces"} replace />
                  }
                />
              ))}
              <Route
                path="*"
                element={
                  ctx ? (
                    <section>
                      <Activity />
                      <h1>Page not found</h1>
                      <Link to="/overview">Return to overview</Link>
                    </section>
                  ) : (
                    <Navigate to="/workspaces" replace />
                  )
                }
              />
            </Routes>
          </Suspense>
        )}
      </main>
    </WorkspaceShell>
  );
}
