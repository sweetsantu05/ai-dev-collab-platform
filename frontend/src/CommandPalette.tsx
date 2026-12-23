import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { request, type Session, type Workspace } from "./api";
import { ErrorNotice } from "./ui";

interface Item {
  id: string;
  label: string;
  group: string;
  run: () => void;
}
export function CommandPalette({
  workspace,
  session,
  workspaces,
  onSwitch,
  toggleTheme,
}: {
  workspace: Workspace;
  session: Session;
  workspaces: Workspace[];
  onSwitch: (id: string) => void;
  toggleTheme: () => void;
}) {
  const [open, setOpen] = useState(false),
    [query, setQuery] = useState(""),
    [debounced, setDebounced] = useState(""),
    [active, setActive] = useState(0);
  const dialog = useRef<HTMLDialogElement>(null),
    input = useRef<HTMLInputElement>(null),
    previous = useRef<HTMLElement | null>(null);
  const navigate = useNavigate();
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen((value) => !value);
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) {
      previous.current = document.activeElement as HTMLElement;
      element.showModal();
      input.current?.focus();
    }
    if (!open) {
      if (element.open) element.close();
      previous.current?.focus();
    }
  }, [open]);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(query.trim()), 200);
    setActive(0);
    return () => clearTimeout(timer);
  }, [query]);
  useEffect(() => {
    setOpen(false);
    setQuery("");
  }, [workspace.id]);
  const results = useQuery({
    queryKey: [session.user.id, workspace.id, "global-search", debounced],
    enabled: open && debounced.length >= 2,
    queryFn: ({ signal }) =>
      request<Record<string, { id: string; label: string; href: string }[]>>(
        "/workspaces/" +
          workspace.id +
          "/search?q=" +
          encodeURIComponent(debounced),
        { signal },
        session.access_token,
      ),
  });
  const close = () => setOpen(false);
  const go = (path: string) => {
    close();
    navigate(path);
  };
  const commands: Item[] = [
    {
      id: "overview",
      label: "Open overview",
      group: "Navigation",
      run: () => go("/overview"),
    },
    {
      id: "my-work",
      label: "Open my work",
      group: "Navigation",
      run: () => go("/my-work"),
    },
    {
      id: "projects",
      label: "Open projects",
      group: "Navigation",
      run: () => go("/projects"),
    },
    {
      id: "assistant",
      label: "Open developer assistant",
      group: "Navigation",
      run: () => go("/intelligence"),
    },
    {
      id: "theme",
      label: "Toggle theme",
      group: "Appearance",
      run: () => {
        toggleTheme();
        close();
      },
    },
    ...workspaces.map((item) => ({
      id: "workspace-" + item.id,
      label: "Switch to " + item.name,
      group: "Workspaces",
      run: () => {
        onSwitch(item.id);
        close();
      },
    })),
  ];
  const filtered = commands.filter(
    (item) => !query || item.label.toLowerCase().includes(query.toLowerCase()),
  );
  const items = [
    ...filtered,
    ...Object.entries(
      query.trim() === debounced ? (results.data ?? {}) : {},
    ).flatMap(([group, values]) =>
      values.map((value) => ({
        id: group + "-" + value.id,
        label: value.label,
        group,
        run: () => go(value.href),
      })),
    ),
  ];
  const pendingSearch =
    query.trim().length >= 2 &&
    (query.trim() !== debounced || results.isFetching);
  useEffect(() => {
    setActive((value) => Math.min(value, Math.max(0, items.length - 1)));
  }, [items.length]);
  useEffect(() => {
    document
      .getElementById("command-" + active)
      ?.scrollIntoView?.({ block: "nearest" });
  }, [active]);
  return (
    <>
      <button
        aria-label="Search workspace and commands"
        onClick={() => setOpen(true)}
      >
        <Search size={16} />
        <span className="desktop">
          {" "}
          Search <kbd>Ctrl K</kbd>
        </span>
      </button>
      <dialog
        ref={dialog}
        aria-label="Workspace command palette"
        className="command-palette"
        onCancel={() => setOpen(false)}
        onClose={() => setOpen(false)}
      >
        <div className="row">
          <h2>Search workspace</h2>
          <button onClick={close} aria-label="Close command palette">
            Close
          </button>
        </div>
        <label>
          Search or choose a command
          <input
            ref={input}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            maxLength={100}
            role="combobox"
            aria-expanded="true"
            aria-controls="command-results"
            aria-activedescendant={
              items[active] ? "command-" + active : undefined
            }
            onKeyDown={(event) => {
              if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                setActive((value) =>
                  items.length
                    ? (value +
                        (event.key === "ArrowDown" ? 1 : -1) +
                        items.length) %
                      items.length
                    : 0,
                );
              }
              if (event.key === "Enter" && items[active]) {
                event.preventDefault();
                items[active].run();
              }
            }}
          />
        </label>
        {pendingSearch && <p role="status">Searching…</p>}
        {results.error && (
          <ErrorNotice error={results.error} retry={results.refetch} />
        )}
        {query.length === 1 && (
          <p>Enter at least two characters to search workspace records.</p>
        )}
        <div role="listbox" id="command-results" aria-label="Search results">
          {items.map((item, index) => (
            <button
              key={item.id}
              id={"command-" + index}
              role="option"
              aria-selected={active === index}
              tabIndex={active === index ? 0 : -1}
              onClick={item.run}
            >
              <small>{item.group}</small>
              {item.label}
            </button>
          ))}
        </div>
        {!items.length && !pendingSearch && (
          <p>No matching commands or records.</p>
        )}
      </dialog>
    </>
  );
}
