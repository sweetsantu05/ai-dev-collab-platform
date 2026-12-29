import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeftToLine,
  ArrowUpRight,
  Bell,
  ChartNoAxesColumnIncreasing,
  BookOpen,
  Boxes,
  ChevronRight,
  Code2,
  FolderGit2,
  FileClock,
  LayoutDashboard,
  ListTodo,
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
import { AppearanceMenu } from "./Appearance";
import { Brand, ErrorNotice, Loading } from "./ui";
import { CommandPalette } from "./CommandPalette";
import { request, json, type Session, type Workspace } from "./api";
import { useNoticeLive } from "./useNoticeLive";
const groups = [
  {
    label: "Workspace",
    items: [
      { path: "/overview", label: "Overview", Icon: LayoutDashboard },
      { path: "/my-work", label: "My work", Icon: ListTodo },
      { path: "/projects", label: "Projects", Icon: Boxes },
    ],
  },
  {
    label: "Engineering",
    items: [
      { path: "/intelligence", label: "AI studio", Icon: Code2 },
      { path: "/repositories", label: "Repositories", Icon: FolderGit2 },
      {
        path: "/intelligence?view=knowledge",
        label: "Knowledge base",
        Icon: BookOpen,
      },
    ],
  },
  {
    label: "Collaboration",
    items: [
      { path: "/collaboration", label: "Collaboration", Icon: MessagesSquare },
    ],
  },
  {
    label: "Insights & team",
    items: [
      { path: "/analytics", label: "Analytics", Icon: ChartNoAxesColumnIncreasing },
      { path: "/team", label: "Team members", Icon: Users },
      { path: "/workspaces", label: "Workspaces", Icon: Settings },
      { path: "/audit", label: "Workspace audit", Icon: FileClock },
    ],
  },
];
interface Props {
  session: Session;
  workspace?: Workspace;
  workspaces: Workspace[];
  onSwitch: (id: string) => void;
  signout: () => Promise<void>;
  theme: string;
  toggleTheme: () => void;
  children: ReactNode;
}
export function WorkspaceShell({
  session,
  workspace,
  workspaces,
  onSwitch,
  signout,
  theme,
  toggleTheme,
  children,
}: Props) {
  const location = useLocation();
  const [compact, setCompact] = useState(
    () => localStorage.getItem("devcollab-sidebar") === "compact",
  );
  const [drawer, setDrawer] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    try {
      localStorage.setItem(
        "devcollab-sidebar",
        compact ? "compact" : "expanded",
      );
    } catch {
      /* Preference is optional. */
    }
  }, [compact]);
  useEffect(() => {
    setDrawer(false);
    document
      .querySelectorAll<HTMLElement>("[popover]")
      .forEach((element) => element.hidePopover?.());
  }, [location.pathname, location.search]);
  useEffect(() => {
    if (drawer) dialog.current?.showModal();
    else dialog.current?.close();
  }, [drawer]);
  const isActive = (path: string) => {
    const [pathname, search] = path.split("?");
    return (
      location.pathname.startsWith(pathname) &&
      (search
        ? location.search.includes(search)
        : !(
            pathname === "/intelligence" &&
            location.search.includes("view=knowledge")
          ))
    );
  };
  const title =
    groups.flatMap((g) => g.items).find((item) => isActive(item.path))?.label ??
    (location.pathname === "/account" ? "Profile" : "Workspace");
  const sidebar = (
    <>
      <div className="brandline">
        <Link to="/overview" aria-label="DevCollab AI">
          <Brand />
        </Link>
        <button
          className="icon mobile"
          aria-label="Close navigation"
          onClick={() => setDrawer(false)}
        >
          <X size={18} />
        </button>
      </div>
      <div className="workspace-select">
        <small className="eyebrow">Your workspace</small>
        <select
          aria-label="Current workspace"
          value={workspace?.id ?? ""}
          onChange={(e) => onSwitch(e.target.value)}
        >
          {!workspace && <option value="">No workspace</option>}
          {workspaces.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}
        </select>
      </div>
      <nav className="side-navigation" aria-label="Main navigation">
        {groups.map((group) => (
          <div className="nav-group" key={group.label}>
            <small className="nav-caption">{group.label}</small>
            {group.items
              .filter((item) => workspace || item.path === "/workspaces")
              .filter((item) => item.path !== "/audit" || ["admin", "owner"].includes(workspace?.role ?? ""))
              .map(({ path, label, Icon }) => (
                <Link
                  key={path}
                  to={path}
                  title={label}
                  aria-label={label}
                  className={isActive(path) ? "active" : ""}
                  aria-current={isActive(path) ? "page" : undefined}
                >
                  <Icon size={17} />
                  <span>{label}</span>
                  {isActive(path) && (
                    <span className="nav-dot" aria-hidden="true" />
                  )}
                </Link>
              ))}
          </div>
        ))}
      </nav>
      <div className="side-bottom">
        <Link
          to="/account"
          aria-label="Profile"
          title="Profile"
          className={location.pathname === "/account" ? "active" : ""}
        >
          <span className="avatar">{session.user.name.slice(0, 1)}</span>
          <span>
            <b>{session.user.name}</b>
            <small>Profile</small>
          </span>
        </Link>
        <a
          className="spec-link"
          href="https://github.com/sweetsantu05/ai-dev-collab-platform/blob/main/SPEC.md"
          target="_blank"
          rel="noreferrer"
          title="Engineering specification"
        >
          <BookOpen size={15} />
          <span>Engineering specification</span>
          <ArrowUpRight size={13} />
        </a>
        <button title="Sign out" onClick={() => void signout()}>
          <LogOut size={16} />
          <span>Sign out</span>
        </button>
        <span className="sidebar-edition">
          DevCollab Liquid <span>WORKSPACE</span>
        </span>
      </div>
    </>
  );
  return (
    <div className={"shell " + (compact ? "compact" : "")}>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <aside className="sidebar liquid-navigation">{sidebar}</aside>
      <dialog
        ref={dialog}
        className="nav-drawer liquid-navigation"
        aria-label="Workspace navigation"
        onCancel={() => setDrawer(false)}
        onClick={(e) => {
          if (e.target === e.currentTarget) {
            const r = e.currentTarget.getBoundingClientRect();
            if (
              e.clientX < r.left ||
              e.clientX > r.right ||
              e.clientY < r.top ||
              e.clientY > r.bottom
            )
              setDrawer(false);
          }
        }}
      >
        {drawer && <div className="drawer-sidebar">{sidebar}</div>}
      </dialog>
      <div className="content">
        <header className="topbar liquid-navigation">
          <button
            className="icon desktop"
            aria-label="Toggle sidebar"
            aria-expanded={!compact}
            onClick={() => setCompact(!compact)}
          >
            <ArrowLeftToLine size={17} />
          </button>
          <button
            className="icon mobile"
            aria-label="Open navigation"
            aria-expanded={drawer}
            onClick={() => setDrawer(true)}
          >
            <Menu size={19} />
          </button>
          <div className="breadcrumbs">
            <span>{workspace?.name ?? "Your workspace"}</span>
            <ChevronRight size={13} />
            <b>{title}</b>
          </div>
          <div className="top-actions">
            {workspace && (
              <CommandPalette
                {...{ workspace, session, toggleTheme }}
                workspaces={workspaces}
                onSwitch={onSwitch}
              />
            )}
            <span className="top-divider" />
            <NotificationCenter
              key={workspace?.id ?? "without-workspace"}
              workspace={workspace}
              session={session}
            />
            <button
              className="icon theme-toggle"
              onClick={toggleTheme}
              aria-label={
                "Switch to " + (theme === "dark" ? "light" : "dark") + " theme"
              }
            >
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            <AppearanceMenu />
            <button
              className="avatar top-avatar"
              popoverTarget="user-menu"
              aria-label="User menu"
            >
              {session.user.name.slice(0, 1)}
            </button>
            <section
              id="user-menu"
              popover="auto"
              className="frosted-overlay user-popover"
              aria-label="Your account"
            >
              <span className="eyebrow">Personal workspace</span>
              <h2>{session.user.name}</h2>
              <p className="caption">{session.user.email}</p>
              <Link className="quick-link" to="/account">
                <Settings size={16} />
                My profile
                <ArrowUpRight size={14} />
              </Link>
              <Link className="quick-link" to="/workspaces">
                <Boxes size={16} />
                Manage workspaces
                <ArrowUpRight size={14} />
              </Link>
              <button className="stretch" onClick={() => void signout()}>
                <LogOut size={16} /> Sign out
              </button>
            </section>
          </div>
        </header>
        {children}
      </div>
      <nav
        className="mobile-dock liquid-navigation"
        aria-label="Mobile navigation"
      >
        {[
          { path: "/overview", label: "Overview", Icon: LayoutDashboard },
          { path: "/projects", label: "Projects", Icon: Boxes },
          { path: "/intelligence", label: "AI studio", Icon: Code2 },
          {
            path: "/collaboration",
            label: "Collaboration",
            Icon: MessagesSquare,
          },
          { path: "/account", label: "Profile", Icon: Settings },
        ]
          .filter((item) => workspace || item.path === "/account")
          .map(({ path, label, Icon }) => (
            <Link
              key={path}
              to={path}
              aria-label={label}
              className={isActive(path) ? "active" : ""}
              aria-current={isActive(path) ? "page" : undefined}
            >
              <Icon size={19} />
              <span>{label === "Collaboration" ? "Messages" : label}</span>
            </Link>
          ))}
      </nav>
    </div>
  );
}
interface Inbox {
  unread: number;
  enabled: boolean;
  next_before: number | null;
  items: {
    id: number;
    seen: boolean;
    kind: string;
    summary: string;
    channel_id: string | null;
    destination: string | null;
    review_id: string | null;
  }[];
}
function NotificationCenter({
  workspace,
  session,
}: {
  workspace?: Workspace;
  session: Session;
}) {
  const cache = useQueryClient();
  useNoticeLive(workspace?.id, session.access_token);
  const [filter, setFilter] = useState("all");
  const [cursors, setCursors] = useState<number[]>([]);
  const before = cursors.at(-1);
  const noticeKey = ["discussion", workspace?.id, session.access_token, "notices"];
  const key = before == null ? noticeKey : [...noticeKey, before];
  const path = "/workspaces/" + workspace?.id + "/notifications";
  const invitations = useQuery({
    queryKey: [session.user.id, "/invitations"],
    enabled: session.user.verified,
    queryFn: ({ signal }) => request<{ id: string; name: string }[]>("/invitations", { signal }, session.access_token),
    refetchInterval: 30000,
  });
  const pendingInvites = invitations.data ?? [];
  const notices = useQuery({
    queryKey: key,
    enabled: !!workspace,
    queryFn: ({ signal }) => request<Inbox>(path + (before == null ? "" : "?before=" + before), { signal }, session.access_token),
    refetchInterval: 30000,
  });
  const mark = useMutation({
    mutationFn: (id?: number) =>
      request(
        path + "/read" + (id ? "?notice_id=" + id : ""),
        json("POST"),
        session.access_token,
      ),
    onSuccess: () => cache.invalidateQueries({ queryKey: noticeKey }),
  });
  const preferences = useMutation({
    mutationFn: (enabled: boolean) =>
      request(
        path + "/preferences",
        json("PUT", { enabled }),
        session.access_token,
      ),
    onSuccess: () => cache.invalidateQueries({ queryKey: noticeKey }),
  });
  if (!workspace && !pendingInvites.length) return null;
  return (
    <>
      <button
        className="icon notification-trigger"
        aria-label="Notifications"
        popoverTarget="notification-menu"
        onClick={() => {
          if (workspace) void notices.refetch();
          if (session.user.verified) void invitations.refetch();
        }}
      >
        <Bell size={18} />
        {(!!notices.data?.unread || pendingInvites.length > 0) && (
          <span className="notification-dot" aria-hidden="true" />
        )}
      </button>
      <section
        id="notification-menu"
        popover="auto"
        className="frosted-overlay notification-popover"
        aria-label="Notification center"
      >
        <div className="row">
          <h2>Notifications</h2>
          <span className="badge accent">
            <span aria-live="polite">{notices.data?.unread ?? 0} unread</span>
          </span>
        </div>
        {pendingInvites.length > 0 && (
          <section aria-label="Workspace invitations" className="notification-preference">
            <b>{pendingInvites.length === 1 ? "Workspace invitation" : "Workspace invitations"}</b>
            <ul>
              {pendingInvites.map(invite => <li key={invite.id}>{invite.name}</li>)}
            </ul>
            <Link to="/workspaces#invitations" className="notice-context-link"
              onClick={() => document.getElementById("notification-menu")?.hidePopover()}>
              View invitations
            </Link>
          </section>
        )}
        {workspace && (
        <div className="segmented" role="group" aria-label="Filter notifications">
          {["all", "unread", "read"].map((value) => (
            <button
              key={value}
              aria-pressed={filter === value}
              onClick={() => setFilter(value)}
            >
              {value[0].toUpperCase() + value.slice(1)}
            </button>
          ))}
        </div>
        )}
        {!workspace ? null : notices.isPending ? (
          <Loading />
        ) : notices.error ? (
          <ErrorNotice error={notices.error} retry={notices.refetch} />
        ) : (
          <>
            <label className="notification-preference preference-toggle">
              <span>
                <b>Workspace notifications</b>
                <small>Choose whether this workspace sends alerts to your inbox.</small>
              </span>
              <input
                type="checkbox"
                aria-label="Receive workspace notifications"
                checked={notices.data.enabled}
                disabled={preferences.isPending}
                onChange={(event) => {
                  const enabled = event.target.checked;
                  const previous = notices.data.enabled;
                  cache.setQueryData<Inbox>(key, (current) =>
                    current ? { ...current, enabled } : current,
                  );
                  preferences.mutate(enabled, {
                    onError: () =>
                      cache.setQueryData<Inbox>(key, (current) =>
                        current ? { ...current, enabled: previous } : current,
                      ),
                  });
                }}
              />
            </label>
            <ul className="notice-list">
              {notices.data.items
                .filter(
                  (n) =>
                    filter === "all" || (filter === "read" ? n.seen : !n.seen),
                )
                .map((n) => (
                  <li key={n.id}>
                    <span
                      role="img"
                      className={"notice-state " + (n.seen ? "read" : "")}
                      aria-label={n.seen ? "Read" : "Unread"}
                    />
                    <span className="notice-copy">
                      <small className="notice-kind">{n.kind.replaceAll(".", " ")}</small>
                      <span>{n.summary}</span>
                      {n.channel_id && n.kind.startsWith("message.") && (
                        <Link
                          className="notice-context-link"
                          to={"/collaboration?channel=" + encodeURIComponent(n.channel_id)}
                          onClick={() =>
                            document.getElementById("notification-menu")?.hidePopover()
                          }
                        >
                          Open related conversation
                        </Link>
                      )}
                      {n.destination && (
                        <Link
                          className="notice-context-link"
                          to={n.destination}
                          onClick={() => document.getElementById("notification-menu")?.hidePopover()}
                        >
                          {n.kind.startsWith("issue.") ? "Open issue" :
                            n.kind.startsWith("sprint.") ? "Open sprint" : "Open repository"}
                        </Link>
                      )}
                      {n.review_id && (
                        <Link
                          className="notice-context-link"
                          to={"/intelligence?review=" + encodeURIComponent(n.review_id)}
                          onClick={() =>
                            document.getElementById("notification-menu")?.hidePopover()
                          }
                        >
                          Open code review
                        </Link>
                      )}
                    </span>
                    {!n.seen && (
                      <button
                        aria-label={`Mark notification read: ${n.summary}`}
                        onClick={() => mark.mutate(n.id)}
                        disabled={mark.isPending}
                      >
                        Mark read
                      </button>
                    )}
                  </li>
                ))}
            </ul>
            {!notices.data.items.some(
              (n) => filter === "all" || (filter === "read" ? n.seen : !n.seen),
            ) && (
              <div className="notification-empty">
                <Bell size={25} />
                <h3>You're all caught up</h3>
                <p>
                  No {filter === "all" ? "" : filter + " "}notifications in the
                  latest page.
                </p>
              </div>
            )}
            {(before != null || notices.data.next_before != null) && (
              <nav aria-label="Notification pages" className="toolbar">
                <button disabled={before == null} onClick={() => setCursors(values => values.slice(0, -1))}>Newer</button>
                <button disabled={notices.data.next_before == null} onClick={() => {
                  const next = notices.data?.next_before;
                  if (next != null) setCursors(values => [...values, next]);
                }}>Older</button>
              </nav>
            )}
            {!!notices.data.unread && (
              <button
                className="stretch"
                disabled={mark.isPending}
                onClick={() => mark.mutate(undefined)}
              >
                Mark all read
              </button>
            )}
          </>
        )}
        {mark.error && <ErrorNotice error={mark.error} />}
        {preferences.error && <ErrorNotice error={preferences.error} />}
        <Link className="quick-link" to="/collaboration">
          Open collaboration <ArrowUpRight size={15} />
        </Link>
      </section>
    </>
  );
}
