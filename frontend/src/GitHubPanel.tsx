import { useEffect, useRef, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { request, json } from "./api";
import { useSearchParams } from "react-router-dom";
import "./styles/repository-premium.css";
import { PrAnalysis } from "./PrAnalysis";

interface Repo {
  id: string;
  slug: string;
  mode: "fixture" | "public" | "configured" | "credential";
  credential_status?: "active" | "expired" | "revoked" | "missing" | "key_unavailable";
  credential_expires_at?: number | null;
  branch: string;
  description: string;
  visibility?: string;
  language?: string;
  embedded_provider?: string;
  embedded_model?: string;
  embedded_chunks?: number;
  indexed_commit?: string;
  indexed_branch?: string;
  indexed_chunks?: number;
  indexed_mode?: string;
  sync_required?: boolean;
  synced_at: string;
  snapshot_limits?: string[];
  branches: string[];
  commits: { sha: string; title: string }[];
  pulls: { number: number; title: string; state: string }[];
}
interface Detail {
  title: string;
  files: { path: string; patch: string }[];
  page_limit?: boolean;
}
interface DiscoveredRepo {
  slug: string;
  owner: string;
  name: string;
  description: string;
  default_branch: string;
  private: boolean;
  language: string;
}
interface Discovery {
  items: DiscoveredRepo[];
  page: number;
  has_more: boolean;
}
export function GitHubPanel({
  workspaceId,
  accessToken,
}: {
  workspaceId: string;
  accessToken: string;
}) {
  const [params, setParams] = useSearchParams();
  const selectedRepo = params.get("repository");
  const directoryRef = useRef<HTMLParagraphElement>(null);
  const returningToDirectory = useRef(false);
  const showAllRepositories = () => {
    returningToDirectory.current = true;
    setParams((current) => {
      const next = new URLSearchParams(current);
      next.delete("repository");
      return next;
    }, { replace: true });
  };
  useEffect(() => {
    if (!selectedRepo && returningToDirectory.current) {
      directoryRef.current?.focus();
      returningToDirectory.current = false;
    }
  }, [selectedRepo]);
  const base = "/workspaces/" + workspaceId + "/github";
  const cache = useQueryClient();
  const key = ["github", workspaceId, accessToken];
  const [mode, setMode] = useState<"fixture" | "public" | "configured" | "credential">(
    "fixture",
  );
  const integration = useQuery({
    queryKey: [...key, "integration-status"],
    queryFn: () =>
      request<{
        configured_available: boolean;
        can_connect_configured: boolean;
        credential_available: boolean;
        can_connect_credential: boolean;
        webhooks_configured: boolean;
        oauth_supported: boolean;
      }>(base + "/integration-status", {}, accessToken),
  });
  const [slug, setSlug] = useState("");
  const [credentialInput, setCredentialInput] = useState("");
  const [credentialExpiry, setCredentialExpiry] = useState(() =>
    new Date(Date.now() + 30 * 86400_000).toISOString().slice(0, 10),
  );
  const [discovery, setDiscovery] = useState<Discovery | null>(null);
  const [discoveryPage, setDiscoveryPage] = useState(1);
  const [discoveryQuery, setDiscoveryQuery] = useState("");
  const [discoveryPending, setDiscoveryPending] = useState(false);
  const [discoveryError, setDiscoveryError] = useState("");
  const [identityError, setIdentityError] = useState("");
  const identity = useQuery({
    queryKey: ["github-identity", accessToken],
    queryFn: () => request<{
      configured: boolean;
      linked: boolean;
      login: string | null;
      repository_access: boolean;
    }>("/github/oauth/status", {}, accessToken),
  });
  const discover = async (page: number) => {
    setDiscoveryPending(true);
    setDiscoveryError("");
    try {
      const found = await request<Discovery>(base + "/discover", json("POST", {
        access_token: credentialInput,
        page,
        query: discoveryQuery,
      }), accessToken);
      setDiscovery(found);
      setDiscoveryPage(page);
    } catch (error) {
      setDiscovery(null);
      setDiscoveryError(error instanceof Error ? error.message : "Repository discovery failed");
    } finally {
      setDiscoveryPending(false);
    }
  };
  const expirySeconds = () => Math.floor(new Date(credentialExpiry + "T23:59:59Z").getTime() / 1000);
  const [branches, setBranches] = useState<Record<string, string>>({});
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [searchMode, setSearchMode] = useState("keyword");
  const [consent, setConsent] = useState(false);
  const embedding = useQuery({
    queryKey: [...key, "embedding-capabilities"],
    queryFn: () =>
      request<{ provider: string; model: string; database_supported: boolean }>(
        base + "/embedding-capabilities",
        {},
        accessToken,
      ),
  });
  const [selected, setSelected] = useState<{
    id: string;
    number: number;
  } | null>(null);
  const [pullState, setPullState] = useState<"all" | "open" | "closed">("all");
  useEffect(() => {
    setSelected(null);
  }, [workspaceId]);
  const repos = useQuery({
    queryKey: key,
    queryFn: ({ signal }) => request<Repo[]>(base, { signal }, accessToken),
  });
  const repository = useQuery({
    queryKey: [...key, selectedRepo],
    enabled: !!selectedRepo,
    queryFn: ({ signal }) =>
      request<Repo>(base + "/" + selectedRepo, { signal }, accessToken),
  });
  const change = useMutation({
    mutationFn: ({ path, options }: { path: string; options: RequestInit }) =>
      request(base + path, options, accessToken),
    onSuccess: async () => {
      setSelected(null);
      setCredentialInput("");
      setDiscovery(null);
      await cache.invalidateQueries({ queryKey: key });
      await cache.invalidateQueries({
        queryKey: [workspaceId, accessToken, "source-search"],
      });
    },
  });
  const detail = useQuery({
    queryKey: [...key, selected],
    enabled: !!selected && (!!repos.data?.some((r) => r.id === selected.id) || repository.data?.id === selected.id),
    queryFn: ({ signal }) =>
      request<Detail>(
        base + "/" + selected!.id + "/pulls/" + selected!.number,
        { signal },
        accessToken,
      ),
  });
  const sources = useQuery({
    queryKey: [
      workspaceId,
      accessToken,
      "source-search",
      query,
      searchMode,
      consent,
    ],
    enabled: !!query,
    queryFn: ({ signal }) =>
      request<{
        mode: string;
        sources: {
          id: string;
          title: string;
          text: string;
          first_line?: number;
          last_line?: number;
          commit?: string;
        }[];
      }>(
        searchMode === "vector"
          ? base + "/vector-search"
          : "/workspaces/" +
              workspaceId +
              "/intel/search?q=" +
              encodeURIComponent(query),
        searchMode === "vector"
          ? { ...json("POST", { query, allow_external: consent }), signal }
          : { signal },
        accessToken,
      ),
  });
  const embeddingReason = (repo: Repo) => {
    if (!repo.indexed_commit) return "Index a source snapshot before generating embeddings.";
    if (embedding.isPending) return "Checking embedding availability…";
    if (embedding.error) return "Embedding availability could not be loaded.";
    if (!embedding.data.database_supported) return "Vector storage is unavailable in this environment.";
    if (embedding.data.provider === "disabled") return "An embedding provider is not configured.";
    return null;
  };
  return (
    <section className="repository-workspace" aria-label="Repository browser">
      <header className="repository-workspace-header">
        <div>
          <span className="eyebrow">INTELLIGENCE / SOURCE</span>
          <h1>Repository browser</h1>
          <p>Browse connected sources, inspect real snapshots, and search indexed code.</p>
        </div>
        <span className="repository-provider-pill">
          {integration.data?.configured_available && integration.data.can_connect_configured ? "Configured access available" : "Public and synthetic sources"}
        </span>
      </header>
      <section className="repository-identity-card" aria-label="GitHub identity">
        <div>
          <span className="eyebrow">ACCOUNT CONNECTION</span>
          <h2>GitHub identity</h2>
          <p>Link your GitHub identity separately from workspace repository access.</p>
        </div>
        {identity.isPending && <p role="status">Checking identity connection…</p>}
        {identity.error && <p role="alert">Identity status unavailable. <button type="button" onClick={() => void identity.refetch()}>Retry</button></p>}
        {identity.data?.linked ? (
          <div className="repository-identity-actions">
            <p>Linked as <strong>{identity.data.login}</strong> · Repository access is managed separately.</p>
            <button type="button" onClick={async () => {
              if (!window.confirm("Unlink this GitHub identity? Connected repositories remain separate.")) return;
              try {
                await request("/github/oauth/status", json("DELETE"), accessToken);
                await cache.invalidateQueries({ queryKey: ["github-identity", accessToken] });
                setIdentityError("");
              } catch (error) {
                setIdentityError(error instanceof Error ? error.message : "Could not unlink identity");
              }
            }}>Unlink identity</button>
          </div>
        ) : identity.data?.configured ? (
          <button type="button" onClick={async () => {
            try {
              const result = await request<{ authorization_url: string }>("/github/oauth/start", json("POST"), accessToken);
              window.location.assign(result.authorization_url);
            } catch (error) {
              setIdentityError(error instanceof Error ? error.message : "Could not start GitHub linking");
            }
          }}>Link GitHub identity</button>
        ) : identity.data && <p>Identity linking is not configured for this environment.</p>}
        {identityError && <p role="alert">{identityError}</p>}
        {params.get("github") === "connected" && <p role="status">GitHub identity connected. Refresh this view if the status has not updated.</p>}
      </section>
      <section className="repository-connect-card" aria-label="Connect repository">
      <form className="repository-connect-form"
        onSubmit={(e) => {
          e.preventDefault();
          change.mutate({
            path: "",
            options: json("POST", {
              mode,
              slug: mode === "fixture" ? "example/compass" : slug,
              ...(mode === "credential" ? {
                access_token: credentialInput,
                expires_at: expirySeconds(),
              } : {}),
            }),
          });
        }}
      >
        <label>
          Repository source{" "}
          <select
            value={mode}
            onChange={(e) => {
              setMode(e.target.value as typeof mode);
              setCredentialInput("");
              setDiscovery(null);
              setDiscoveryError("");
            }}
          >
            <option value="fixture">Synthetic example</option>
            <option value="public">Public GitHub repository</option>
            <option
              value="configured"
              disabled={
                !integration.data?.configured_available ||
                !integration.data?.can_connect_configured
              }
            >
              Configured GitHub access (administrator)
            </option>
            <option
              value="credential"
              disabled={!integration.data?.credential_available || !integration.data?.can_connect_credential}
            >
              Repository-specific read credential (administrator)
            </option>
          </select>
        </label>
        {mode !== "fixture" && (
          <label>
            Owner/repository{" "}
            <input
              required
              maxLength={140}
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
            />
          </label>
        )}
        {mode === "credential" && (
          <div className="repository-credential-fields">
            <p>Use a fine-grained GitHub token limited to this repository with read-only access. The token is encrypted server-side and never displayed again.</p>
            <label>Repository read token
              <input type="password" autoComplete="new-password" required maxLength={512}
                value={credentialInput} onChange={(e) => { setCredentialInput(e.target.value); setDiscovery(null); }} />
            </label>
            <label>Token expires on
              <input type="date" required min={new Date(Date.now() + 86400_000).toISOString().slice(0, 10)}
                value={credentialExpiry} onChange={(e) => setCredentialExpiry(e.target.value)} />
            </label>
            <label>Filter the current discovery page
              <input maxLength={100} value={discoveryQuery} onChange={(e) => setDiscoveryQuery(e.target.value)} />
            </label>
            <button type="button" disabled={!credentialInput || discoveryPending}
              onClick={() => void discover(1)}>{discoveryPending ? "Finding repositories…" : "Discover accessible repositories"}</button>
          </div>
        )}
        <button disabled={change.isPending}>Connect repository</button>
      </form>
      {mode === "credential" && discoveryError && <p role="alert">{discoveryError}</p>}
      {mode === "credential" && discovery && (
        <div className="repository-discovery" aria-label="Accessible repositories">
          <h3>Accessible repositories · page {discovery.page}</h3>
          {discovery.items.length === 0 && <p>No matching repositories on this page.</p>}
          <ul>{discovery.items.map((item) => <li key={item.slug}>
            <div><strong>{item.slug}</strong><span>{item.private ? "Private" : "Public"} · {item.language || "Language unknown"} · {item.default_branch}</span><p>{item.description}</p></div>
            <button type="button" onClick={() => setSlug(item.slug)}>Select repository</button>
          </li>)}</ul>
          <div className="repository-discovery-pages">
            <button type="button" disabled={discoveryPending || discoveryPage <= 1} onClick={() => void discover(discoveryPage - 1)}>Previous</button>
            <button type="button" disabled={discoveryPending || !discovery.has_more} onClick={() => void discover(discoveryPage + 1)}>Next</button>
          </div>
        </div>
      )}
      {change.isPending && (
        <p role="status">Repository operation in progress…</p>
      )}
      {change.error && <p role="alert">{change.error.message}</p>}
      </section>
      <div className="repository-main-grid">
      <section className="repository-directory" aria-label="Connected repositories">
      <p ref={directoryRef} tabIndex={-1} className="repository-directory-heading">Connected repositories</p>
      {selectedRepo && <button className="repository-back" onClick={showAllRepositories}>Show all repositories</button>}
      {repos.isLoading && <p role="status">Loading repositories…</p>}
      {repos.error && (
        <p role="alert">
          {repos.error.message}{" "}
          <button onClick={() => repos.refetch()}>Retry</button>
        </p>
      )}
      {!selectedRepo && repos.data?.length === 0 && <p className="repository-empty">No repositories connected. Connect a source above to browse its snapshots and index.</p>}
      {selectedRepo && repository.isPending && (
        <p role="status">Loading repository…</p>
      )}
      {repository.error && <div className="repository-unavailable" role="alert"><b>Repository unavailable</b><p>The connection may have been removed, access may have changed, or the service may be unavailable.</p><button onClick={() => void repository.refetch()}>Retry repository</button></div>}
      {(selectedRepo
        ? repository.data
          ? [repository.data]
          : []
        : repos.data
      )?.map((repo) => (
        <article className="repository-card" key={repo.id}>
          <h2>{repo.slug}</h2>
          <p>
            {repo.mode === "fixture"
              ? "Synthetic example"
              : repo.mode === "configured"
                ? "Configured GitHub access"
                : repo.mode === "credential"
                  ? "Repository-specific credential"
                : "Public GitHub"}{" "}
            · {repo.branch}
          </p>
          <p>{repo.description}</p>
          <p>{repo.visibility ?? "Visibility unavailable"} · {repo.language || "Language unknown"}</p>
          <p>
            Last synced <time dateTime={repo.synced_at}>{new Date(repo.synced_at).toLocaleString()}</time>
            {repo.sync_required && " · Updates available"}
          </p>
          {repo.mode === "credential" && <p role="status">
            Credential {repo.credential_status?.replace("_", " ") ?? "unavailable"}
            {repo.credential_expires_at ? <> · Expires <time dateTime={new Date(repo.credential_expires_at * 1000).toISOString()}>{new Date(repo.credential_expires_at * 1000).toLocaleDateString()}</time></> : null}
          </p>}
          {repo.mode === "credential" && integration.data?.can_connect_credential && (
            <CredentialLifecycle base={base} repo={repo} accessToken={accessToken}
              onChanged={() => void cache.invalidateQueries({ queryKey: key })} />
          )}
          {!!repo.snapshot_limits?.length && (
            <p>Preview limit reached for {repo.snapshot_limits.join(", ")}.</p>
          )}
          <label>
            Index branch for {repo.slug}
            <select
              value={branches[repo.id] ?? repo.branch}
              onChange={(e) =>
                setBranches({ ...branches, [repo.id]: e.target.value })
              }
            >
              {!repo.branches.includes(repo.branch) && <option>{repo.branch}</option>}
              {repo.branches.map((branch) => (
                <option key={branch}>{branch}</option>
              ))}
            </select>
          </label>
          <RepositoryIndexControls
            workspaceId={workspaceId}
            accessToken={accessToken}
            repo={repo}
            branch={branches[repo.id] ?? repo.branch}
            unavailable={change.isPending || repo.branches.length === 0 || (repo.mode === "credential" && repo.credential_status !== "active")}
          />
          {repo.indexed_commit && (
            <p>
              Keyword index · {repo.indexed_chunks} chunks ·{" "}
              {repo.indexed_branch} · commit {repo.indexed_commit.slice(0, 7)}
            </p>
          )}
          <button
            disabled={change.isPending || (repo.mode === "credential" && repo.credential_status !== "active")}
            onClick={() =>
              change.mutate({
                path: "/" + repo.id + "/sync",
                options: json("POST"),
              })
            }
          >
            {repo.sync_required ? "Sync required" : "Sync"}
          </button>{" "}
          {(repo.mode !== "credential" || integration.data?.can_connect_credential) && <button
            disabled={change.isPending}
            onClick={() => {
              if (window.confirm("Disconnect " + repo.slug + "?"))
                change.mutate({
                  path: "/" + repo.id,
                  options: json("DELETE"),
                });
            }}
          >
            Disconnect
          </button>}
          <button
            aria-describedby={embeddingReason(repo) ? "embedding-reason-" + repo.id : undefined}
            disabled={
              change.isPending ||
              !repo.indexed_commit ||
              !embedding.data?.database_supported ||
              embedding.data?.provider === "disabled"
            }
            onClick={() =>
              change.mutate({
                path: "/" + repo.id + "/embeddings",
                options: json("POST", { allow_external: consent }),
              })
            }
          >
            Generate embeddings
          </button>
          {embeddingReason(repo) && (
            <p id={"embedding-reason-" + repo.id}>{embeddingReason(repo)}</p>
          )}
          {repo.embedded_model && (
            <p>
              Vectors: {repo.embedded_chunks} chunks · {repo.embedded_provider}{" "}
              · {repo.embedded_model}
            </p>
          )}
          <details>
            <summary>Branches ({repo.branches.length})</summary>
            <ul>
              {repo.branches.map((b) => (
                <li key={b}>{b}</li>
              ))}
            </ul>
          </details>
          <details>
            <summary>Recent commits ({repo.commits.length})</summary>
            <ul>
              {repo.commits.map((c) => (
                <li key={c.sha}>
                  <code>{c.sha.slice(0, 7)}</code> {c.title}
                </li>
              ))}
            </ul>
          </details>
          <h3>Pull requests</h3>
          <label>Pull request status <select value={pullState} onChange={event => { setPullState(event.target.value as "all" | "open" | "closed"); setSelected(null); }}>
            <option value="all">All</option><option value="open">Open</option><option value="closed">Closed</option>
          </select></label>
          {!repo.pulls.length && <p>No recent pull requests.</p>}
          {repo.pulls.length > 0 && pullState !== "all" && !repo.pulls.some(p => p.state === pullState) && <p>No {pullState} pull requests in this bounded snapshot.</p>}
          {repo.pulls.filter(p => pullState === "all" || p.state === pullState).map((p) => (
            <button
              key={p.number}
              onClick={() => setSelected({ id: repo.id, number: p.number })}
            >
              #{p.number} {p.title} ({p.state})
            </button>
          ))}
          {selected?.id === repo.id && (
            <div>
              {detail.isLoading && <p>Loading changes…</p>}
              {detail.error && <p role="alert">{detail.error.message}</p>}
              {detail.data?.page_limit && <p>Showing the first {detail.data.files.length} changed files.</p>}
              {detail.data?.files.map((f) => (
                <details key={f.path} open>
                  <summary>{f.path}</summary>
                  <pre style={{ overflowX: "auto" }}>
                    {f.patch || "Diff unavailable"}
                  </pre>
                </details>
              ))}
              {detail.data && <PrAnalysis
                key={selected.id + ":" + selected.number}
                path={base + "/" + selected.id + "/pulls/" + selected.number}
                accessToken={accessToken}
              />}
            </div>
          )}
        </article>
      ))}
      </section>
      <section className="repository-search-pane" aria-labelledby="repository-search-title">
      <header className="repository-search-header">
      <span className="eyebrow">RETRIEVAL</span><h2 id="repository-search-title">Workspace code and knowledge search</h2>
      </header>
      <p>
        Embedding provider: {embedding.data?.provider ?? "loading"} ·{" "}
        {embedding.data?.model}
      </p>
      <label className="check">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
        />
        Allow selected source and queries to be sent to the configured external
        embedding provider
      </label>
      <label>
        Search mode
        <select
          value={searchMode}
          onChange={(e) => {
            setSearchMode(e.target.value);
            setQuery("");
          }}
        >
          <option value="keyword">Keyword</option>
          <option
            value="vector"
            disabled={
              !embedding.data?.database_supported ||
              embedding.data?.provider === "disabled"
            }
          >
            {embedding.data?.provider === "demo"
              ? "Deterministic test vectors"
              : "Semantic vectors"}
          </option>
        </select>
      </label>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          setQuery(search.trim());
        }}
      >
        <label>
          Search indexed source
          <input
            required
            minLength={1}
            maxLength={300}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </label>
        <button>Search sources</button>
      </form>
      {query && sources.isPending && <p role="status">Searching…</p>}
      {sources.error && <p role="alert">{sources.error.message}</p>}
      {sources.data && (
        <>
          <p>{sources.data.mode} retrieval</p>
          {sources.data.sources.length === 0 ? (
            <p>No matching sources.</p>
          ) : (
            sources.data.sources.map((source) => (
              <article key={source.id}>
                <h3>{source.title}</h3>
                {source.first_line && (
                  <p>
                    Lines {source.first_line}–{source.last_line} · commit{" "}
                    {source.commit}
                  </p>
                )}
                <pre>{source.text}</pre>
              </article>
            ))
          )}
        </>
      )}
      </section>
      </div>
    </section>
  );
}


function CredentialLifecycle({ base, repo, accessToken, onChanged }: {
  base: string;
  repo: Repo;
  accessToken: string;
  onChanged: () => void;
}) {
  const [token, setToken] = useState("");
  const [expires, setExpires] = useState(() => new Date(Date.now() + 30 * 86400_000).toISOString().slice(0, 10));
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const replace = async () => {
    setPending(true);
    setError("");
    try {
      await request(base + "/" + repo.id + "/credential", json("PUT", {
        access_token: token,
        expires_at: Math.floor(new Date(expires + "T23:59:59Z").getTime() / 1000),
      }), accessToken);
      setToken("");
      setMessage("Repository credential replaced.");
      onChanged();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not replace credential");
    } finally {
      setPending(false);
    }
  };
  return <details className="repository-credential-management">
    <summary>Manage repository credential</summary>
    <p>Replace an expired or revoked read token. Revoke it here and at GitHub when no longer needed.</p>
    <form onSubmit={(event) => { event.preventDefault(); void replace(); }}>
      <label>New read token
        <input type="password" autoComplete="new-password" required maxLength={512}
          value={token} onChange={(event) => setToken(event.target.value)} />
      </label>
      <label>New expiry date
        <input type="date" required min={new Date(Date.now() + 86400_000).toISOString().slice(0, 10)}
          value={expires} onChange={(event) => setExpires(event.target.value)} />
      </label>
      <button disabled={pending}>Replace credential</button>
    </form>
    <button type="button" disabled={pending || repo.credential_status === "revoked"}
      onClick={async () => {
        if (!window.confirm("Revoke the local credential for " + repo.slug + "? This will stop synchronization.")) return;
        setPending(true);
        setError("");
        try {
          await request(base + "/" + repo.id + "/credential/revoke", json("POST"), accessToken);
          setToken("");
          setMessage("Local credential revoked. Revoke it at GitHub too.");
          onChanged();
        } catch (caught) {
          setError(caught instanceof Error ? caught.message : "Could not revoke credential");
        } finally {
          setPending(false);
        }
      }}>Revoke local credential</button>
    {message && <p role="status">{message}</p>}
    {error && <p role="alert">{error}</p>}
  </details>;
}


interface IndexJob {
  id: string;
  branch: string;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  attempt: number;
  files_processed: number;
  files_total: number | null;
  error: string | null;
  can_manage: boolean;
}

function RepositoryIndexControls({
  workspaceId, accessToken, repo, branch, unavailable,
}: {
  workspaceId: string;
  accessToken: string;
  repo: Repo;
  branch: string;
  unavailable: boolean;
}) {
  const cache = useQueryClient();
  const key = ["github", workspaceId, accessToken, "index-job", repo.id];
  const path = "/workspaces/" + workspaceId + "/github/" + repo.id + "/index-jobs";
  const identity = useRef<{ branch: string; key: string } | null>(null);
  const latest = useQuery({
    queryKey: key,
    queryFn: ({ signal }) => request<IndexJob | null>(path + "/latest", { signal }, accessToken),
    refetchInterval: query => {
      const status = query.state.data?.status;
      return status === "queued" || status === "running" ? 1000 : 30000;
    },
  });
  const submit = useMutation({
    mutationFn: (target: string) => {
      if (identity.current?.branch !== target) {
        identity.current = { branch: target, key: crypto.randomUUID() };
      }
      return request<IndexJob>(path, json("POST", {
        branch: target, request_key: identity.current.key,
      }), accessToken);
    },
    onSuccess: job => {
      identity.current = null;
      cache.setQueryData(key, job);
      void cache.invalidateQueries({ queryKey: key });
    },
  });
  const cancel = useMutation({
    mutationFn: (id: string) => request<IndexJob>(path + "/" + id + "/cancel", json("POST"), accessToken),
    onSuccess: job => cache.setQueryData(key, job),
  });
  const job = latest.data;
  useEffect(() => {
    if (job?.status === "succeeded") {
      void cache.invalidateQueries({ queryKey: ["github", workspaceId, accessToken] });
      void cache.invalidateQueries({ queryKey: [workspaceId, accessToken, "source-search"] });
    }
  }, [job?.id, job?.status, cache, workspaceId, accessToken]);
  const active = job?.status === "queued" || job?.status === "running";
  const error = submit.error ?? cancel.error ?? latest.error;
  return (
    <section className="repository-index-controls" aria-label={"Indexing " + repo.slug}>
      <button disabled={unavailable || active || submit.isPending} onClick={() => submit.mutate(branch)}>
        Index source snapshot
      </button>
      {job && <p role="status">
        {job.status === "queued" ? "Queued for indexing" : job.status === "running" ? "Indexing" :
          job.status === "succeeded" ? "Index published" : job.status === "failed" ? "Indexing failed" : "Indexing cancelled"}
        {" · "}{job.branch}
      </p>}
      {job?.status === "running" && job.files_total !== null && (
        <p>{job.files_processed} of {job.files_total} eligible files examined</p>
      )}
      {job?.error && <p>{job.error}</p>}
      {error && <p role="alert">{error.message}</p>}
      {job && active && job.can_manage && (
        <button disabled={cancel.isPending} onClick={() => cancel.mutate(job.id)}>Cancel indexing</button>
      )}
      {job && (job.status === "failed" || job.status === "cancelled") && job.can_manage && (
        <button disabled={submit.isPending || unavailable} onClick={() => submit.mutate(job.branch)}>Retry indexing</button>
      )}
    </section>
  );
}
