import { Component, useEffect, useState, type ReactNode } from "react";
import {
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  ArrowLeftToLine,
  Boxes,
  BookOpen,
  ChevronRight,
  Code2,
  FolderGit2,
  LayoutDashboard,
  LogOut,
  Menu,
  MessagesSquare,
  Moon,
  Plus,
  Settings,
  Sun,
  Users,
  X,
} from "lucide-react";
import { Auth } from "./Auth";
import { CommandPalette } from "./CommandPalette";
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
import { Account, Onboarding, Overview, Team, useRead } from "./Workspace";
import { Projects, ProjectPage } from "./Projects";
import { Brand, ErrorNotice, Loading } from "./ui";
import { IntelPanel } from "./IntelPanel";
import { CollaborationPanel } from "./CollaborationPanel";
import { GitHubPanel } from "./GitHubPanel";
const links = [
  { path: "/overview", label: "Overview", Icon: LayoutDashboard },
  { path: "/projects", label: "Projects", Icon: Boxes },
  { path: "/collaboration", label: "Collaboration", Icon: MessagesSquare },
  { path: "/repositories", label: "Repositories", Icon: FolderGit2 },
  { path: "/intelligence", label: "AI studio", Icon: Code2 },
  { path: "/team", label: "Team members", Icon: Users },
];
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
export function App() {
  const location = useLocation();
  const [session, setSession] = useState<Session | null>(null),
    [ready, setReady] = useState(false),
    [bootError, setBootError] = useState<unknown>(null);
  const cache = useQueryClient();
  useEffect(() => {
    const stop = listenSession((value) => {
      if (!value) cache.clear();
      setSession(value);
    });
    void refresh()
      .catch((e) => {
        if (e.status !== 401 && e.status !== 403) setBootError(e);
      })
      .finally(() => setReady(true));
    return stop;
  }, [cache]);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("devcollab-theme") ?? "light",
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("devcollab-theme", theme);
  }, [theme]);
  if (!ready) return <Loading />;
  if (
    ["/forgot-password", "/reset-password", "/verify-email"].includes(
      location.pathname,
    )
  )
    return <Recovery key={location.pathname} />;
  if (!session)
    return (
      <>
        {bootError != null && (
          <ErrorNotice
            error={bootError}
            retry={() => window.location.reload()}
          />
        )}
        <Routes>
          <Route path="/" element={<Auth onSession={setSession} />} />
          <Route path="/login" element={<Auth onSession={setSession} />} />
          <Route path="/register" element={<Auth onSession={setSession} />} />
          <Route path="*" element={<Navigate replace to="/login" />} />
        </Routes>
      </>
    );
  return (
    <Shell
      session={session}
      signout={async () => {
        await request("/auth/logout", json("POST"), session.access_token);
        cancelRefresh();
        cache.clear();
        setSession(null);
      }}
      theme={theme}
      toggleTheme={() => setTheme(theme === "dark" ? "light" : "dark")}
    />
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
    [drawer, setDrawer] = useState(false),
    [compact, setCompact] = useState(false),
    [error, setError] = useState<unknown>(null);
  const workspace = q.data?.find((w) => w.id === chosen) ?? q.data?.[0],
    loc = useLocation();
  useEffect(() => {
    setDrawer(false);
  }, [loc.pathname]);
  const ctx = workspace ? { workspace, session } : null;
  const panel = workspace
    ? { workspaceId: workspace.id, accessToken: session.access_token }
    : null;
  const switchWorkspace = (id: string) => {
    setChosen(id);
    localStorage.setItem("devcollab-workspace", id);
    navigate("/overview");
  };
  const pageTitle =
    links.find((x) => loc.pathname.startsWith(x.path))?.label ??
    (loc.pathname === "/account" ? "Profile" : "Workspaces");
  return (
    <div
      className={
        "shell " + (compact ? "compact " : "") + (drawer ? "drawer-open" : "")
      }
    >
      <a className="skip" href="#main">
        Skip to content
      </a>
      {drawer && (
        <button
          className="scrim"
          aria-label="Close navigation"
          onClick={() => setDrawer(false)}
        />
      )}
      <aside className="sidebar">
        <div className="brandline">
          <Link to="/overview">
            <Brand />
          </Link>
          <button
            className="icon mobile"
            aria-label="Close navigation"
            onClick={() => setDrawer(false)}
          >
            <X />
          </button>
        </div>
        <div className="workspace-select">
          <small className="eyebrow">Workspace</small>
          <select
            aria-label="Current workspace"
            value={workspace?.id ?? ""}
            onChange={(e) => switchWorkspace(e.target.value)}
          >
            {!workspace && <option>No workspace</option>}
            {q.data?.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name}
              </option>
            ))}
          </select>
          <Link to="/workspaces" title="Manage workspaces">
            <Plus size={16} /> Workspaces
          </Link>
        </div>
        <nav aria-label="Main navigation">
          {workspace &&
            links.map(({ path, label, Icon }) => (
              <NavLink key={path} title={label} to={path}>
                <Icon size={18} />
                <span>{label}</span>
              </NavLink>
            ))}
        </nav>
        <div className="side-bottom">
          <NavLink to="/account" title="Profile">
            <Settings size={18} />
            <span>Profile</span>
          </NavLink>
          <a
            href="https://github.com/sweetsantu05/ai-dev-collab-platform/blob/main/SPEC.md"
            target="_blank"
            rel="noreferrer"
            title="Engineering specification"
          >
            <BookOpen size={18} />
            <span>Engineering specification</span>
          </a>
          <button
            onClick={async () => {
              try {
                await signout();
              } catch (e) {
                setError(e);
              }
            }}
            title="Sign out"
          >
            <LogOut size={18} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>
      <div className="content">
        <header className="topbar">
          <button
            className="icon desktop"
            aria-label="Toggle sidebar"
            onClick={() => setCompact(!compact)}
          >
            <ArrowLeftToLine size={17} />
          </button>
          <button
            className="icon mobile"
            aria-label="Open navigation"
            onClick={() => setDrawer(true)}
          >
            <Menu />
          </button>
          <span>{workspace?.name ?? "Workspace"}</span>
          <ChevronRight size={14} />
          <b>{pageTitle}</b>
          <div className="top-actions">
            {workspace && (
              <CommandPalette
                {...{ workspace, session, toggleTheme }}
                workspaces={q.data ?? []}
                onSwitch={switchWorkspace}
              />
            )}
            <button
              className="icon"
              onClick={toggleTheme}
              aria-label={
                "Switch to " + (theme === "dark" ? "light" : "dark") + " theme"
              }
            >
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            <Link className="avatar" to="/account" aria-label="My profile">
              {session.user.name.slice(0, 1)}
            </Link>
          </div>
        </header>
        <main id="main" key={workspace?.id ?? "setup"}>
          {error != null && <ErrorNotice error={error} />}
          {q.isPending ? (
            <Loading />
          ) : q.error ? (
            <ErrorNotice error={q.error} retry={q.refetch} />
          ) : (
            <Routes>
              <Route
                path="/workspaces"
                element={<Onboarding session={session} />}
              />
              <Route path="/account" element={<Account session={session} />} />
              {ctx && panel ? (
                <>
                  <Route path="/overview" element={<Overview {...ctx} />} />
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
          )}
        </main>
      </div>
    </div>
  );
}
