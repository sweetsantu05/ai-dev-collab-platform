import {
  useState,
  useEffect,
  useRef,
  isValidElement,
  type ReactNode,
} from "react";
import { useSearchParams } from "react-router-dom";
import { ToolsPanel, type ReviewIssueDraft } from "./ToolsPanel";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { request, json, streamRequest } from "./api";
import { Form, field, Loading, ErrorNotice } from "./ui";
import "./styles/assistant-premium.css";

interface Props {
  path: string;
  token: string;
}
interface Document {
  project_id: string | null;
  author_name: string | null;
  updated_at: string;
  id: string;
  title: string;
  body: string;
  tags: string[];
  version: number;
  archived: boolean;
}
interface Source {
  id: string;
  title: string;
  text: string;
  kind: string;
  first_line?: number;
  last_line?: number;
  commit?: string;
}
interface Message {
  retrieval_mode?: string;
  project_id?: string | null;
  repository_id?: string | null;
  document_ids?: string[];
  question: string;
  answer: string;
  provider: string;
  sources: Source[];
  citations?: { number: number; source_id: string; kind: string }[];
}
interface Thread {
  id: string;
  title: string;
  messages: Message[];
}

export function SafeMarkdown({ body, allowLinks = true }: { body: string; allowLinks?: boolean }) {
  return (
    <div className="markdown">
      <Markdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        disallowedElements={["img"]}
        components={{
          a: (props) => allowLinks
            ? <a {...props} target="_blank" rel="noreferrer noopener" />
            : <span>{props.children}</span>,
          pre: ({ children }) => <MarkdownCodeBlock>{children}</MarkdownCodeBlock>,
        }}
      >
        {body}
      </Markdown>
    </div>
  );
}

function markdownText(node: ReactNode): string {
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(markdownText).join("");
  if (isValidElement<{ children?: ReactNode }>(node))
    return markdownText(node.props.children);
  return "";
}

function MarkdownCodeBlock({ children }: { children: ReactNode }) {
  const [expanded, setExpanded] = useState(false);
  const [copyStatus, setCopyStatus] = useState("");
  const codeElement = isValidElement<{
    className?: string;
    children?: ReactNode;
  }>(children)
    ? children
    : null;
  const language =
    codeElement?.props.className?.match(/language-([\w-]+)/)?.[1] ?? "text";
  const source = markdownText(codeElement?.props.children ?? children);
  const copy = async () => {
    try {
      await window.navigator.clipboard.writeText(source);
      setCopyStatus("Copied");
    } catch {
      setCopyStatus("Copy failed");
    }
  };
  return (
    <div className="assistant-code-block">
      <header>
        <span className="assistant-code-language">{language}</span>
        <div role="group" aria-label="Code block controls">
          <span aria-live="polite">{copyStatus}</span>
          <button type="button" onClick={() => void copy()}>
            {copyStatus === "Copied" ? "Copied code" : "Copy code"}
          </button>
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((value) => !value)}
          >
            {expanded ? "Collapse code" : "Expand code"}
          </button>
        </div>
      </header>
      <pre className={expanded ? "assistant-code-expanded" : ""}>
        {children}
      </pre>
    </div>
  );
}

export function KnowledgeAssistant({ path, token, reviewDraft }: Props & {reviewDraft?: ReviewIssueDraft | null}) {
  const [params, setParams] = useSearchParams();
  const [tab, setTab] = useState<"assistant" | "knowledge">(
    params.get("view") === "knowledge" ? "knowledge" : "assistant",
  );
  useEffect(() => {
    setTab(params.get("view") === "knowledge" ? "knowledge" : "assistant");
  }, [params]);
  const provider = useQuery({
    queryKey: [path, token, "capabilities"],
    queryFn: () =>
      request<{
        provider: string;
        retrieval: string;
        model: string;
        vector_supported: boolean;
        embedding_provider: string;
      }>(path + "/capabilities", {}, token),
  });
  return (
    <section>
      <h2>Developer knowledge</h2>
      <ToolsPanel path={path} token={token} reviewDraft={reviewDraft} />
      {provider.error ? (
        <ErrorNotice error={provider.error} />
      ) : (
        <p>
          {provider.data
            ? provider.data.provider +
              " · " +
              provider.data.model +
              " · " +
              provider.data.retrieval +
              " retrieval"
            : "Loading provider…"}
        </p>
      )}
      <nav className="tabs" aria-label="Knowledge views">
        <button
          aria-pressed={tab === "assistant"}
          onClick={() => {
            if (tab !== "assistant") {
              setTab("assistant");
              setParams({});
            }
          }}
        >
          Developer assistant
        </button>
        <button
          aria-pressed={tab === "knowledge"}
          onClick={() => {
            if (tab !== "knowledge") {
              setTab("knowledge");
              setParams({ view: "knowledge" });
            }
          }}
        >
          Knowledge documents
        </button>
      </nav>
      {tab === "assistant" ? (
        <Assistant
          key={path + token}
          {...{ path, token }}
          vectorAvailable={provider.data?.vector_supported}
          providerName={provider.data?.provider}
        />
      ) : (
        <Knowledge key={path + token} {...{ path, token }} />
      )}
    </section>
  );
}

function Assistant({
  path,
  token,
  vectorAvailable = false,
  providerName,
}: Props & { vectorAvailable?: boolean; providerName?: string }) {
  const [params, setParams] = useSearchParams();
  const [contextMode, setContextMode] = useState<
    "workspace" | "project" | "repository" | "documents"
  >("workspace");
  const [retrievalMode, setRetrievalMode] = useState<"keyword" | "vector" | "hybrid">("keyword");
  const cache = useQueryClient(),
    [selected, setSelected] = useState(params.get("conversation") ?? "");
  useEffect(() => {
    setSelected(params.get("conversation") ?? "");
  }, [params]);
  const key = [path, token, "conversations"];
  const history = useQuery({
    queryKey: key,
    queryFn: () =>
      request<{ id: string; title: string }[]>(
        path + "/conversations",
        {},
        token,
      ),
  });
  const projects = useQuery({
    queryKey: [path, token, "assistant-projects"],
    enabled: contextMode === "project",
    queryFn: () =>
      request<{ id: string; name: string }[]>(
        path.replace(/\/intel$/, "/projects?limit=200"),
        {},
        token,
      ),
  });
  const repositories = useQuery({
    queryKey: [path, token, "assistant-repositories"],
    enabled: contextMode === "repository",
    queryFn: () =>
      request<{ id: string; slug: string }[]>(
        path.replace(/\/intel$/, "/github"), {}, token,
      ),
  });
  const documents = useQuery({
    queryKey: [path, token, "assistant-documents"],
    enabled: contextMode === "documents",
    queryFn: () => request<Document[]>(path + "/knowledge", {}, token),
  });
  const [historySearch, setHistorySearch] = useState("");
  const [draft, setDraft] = useState("");
  const composerRef = useRef<HTMLTextAreaElement>(null);
  const thread = useQuery({
    queryKey: [...key, selected],
    enabled: !!selected,
    queryFn: () =>
      request<Thread>(path + "/conversations/" + selected, {}, token),
  });
  const requestPath = path.replace(/\/intel$/, "/assistant/requests");
  const storageKey = "assistant-request:" + path;
  const [generation, setGeneration] = useState<{
    id: string;
    attempt: number;
    status: string;
    partial: string;
    question?: string | null;
    retrieval_mode?: string | null;
    project_id?: string | null;
    repository_id?: string | null;
    document_ids?: string[];
    conversation_id?: string | null;
  } | null>(null);
  const [partial, setPartial] = useState("");
  const [erased, setErased] = useState(false);
  const [retryConsent, setRetryConsent] = useState(false);
  const [generationOffset, setGenerationOffset] = useState(0);
  const [historyError, setHistoryError] = useState<unknown>(null);
  const savedGenerations = useQuery({
    queryKey: [path, token, "saved-generations", generationOffset],
    queryFn: () =>
      request<{ id: string; status: string; content_removed: boolean }[]>(
        requestPath + "?offset=" + generationOffset,
        {},
        token,
      ),
  });
  async function selectGeneration(id: string) {
    const row = await request<NonNullable<typeof generation>>(
      requestPath + "/" + id,
      {},
      token,
    );
    setGeneration(row);
    setPartial(row.partial);
    setRetryConsent(false);
    setHistoryError(null);
    setErased(false);
    sessionStorage.setItem(storageKey, id);
  }

  const [streamProvider, setStreamProvider] = useState("");
  const controller = useRef<AbortController | null>(null);
  const submission = useRef<{ signature: string; key: string } | null>(null);
  useEffect(() => {
    const id = sessionStorage.getItem(storageKey);
    if (id)
      request<NonNullable<typeof generation>>(requestPath + "/" + id, {}, token)
        .then((row) => {
          setGeneration(row);
          setPartial(row.partial);
        })
        .catch(() => sessionStorage.removeItem(storageKey));
    return () => controller.current?.abort();
  }, [requestPath, token, storageKey]);
  async function consume(
    row: NonNullable<typeof generation>,
    allowExternal = false,
  ) {
    setGeneration(row);
    setErased(false);
    setPartial(row.partial);
    sessionStorage.setItem(storageKey, row.id);
    const abort = new AbortController();
    controller.current = abort;
    const response = await streamRequest(
      requestPath + "/" + row.id + "/stream",
      { attempt: row.attempt, allow_external: allowExternal },
      token,
      abort.signal,
    );
    setGeneration({ ...row, status: "running" });
    const reader = response.body?.getReader();
    if (!reader) throw new Error("Streaming unavailable");
    const decoder = new TextDecoder();
    let pending = "",
      done = false;
    try {
      while (true) {
        const item = await reader.read();
        if (item.done) break;
        pending += decoder.decode(item.value, { stream: true });
        if (pending.length > 250000) throw new Error("Invalid stream size");
        let end;
        while ((end = pending.indexOf("\n")) >= 0) {
          const frame = JSON.parse(pending.slice(0, end));
          pending = pending.slice(end + 1);
          if (frame.type === "start") setStreamProvider(frame.provider);
          if (frame.type === "delta") setPartial((text) => text + frame.text);
          if (frame.type === "error" || frame.type === "stopped")
            throw new Error(frame.message ?? "Generation stopped");
          if (frame.type === "done") {
            done = true;
            setSelected(frame.conversation_id);
            setParams({ conversation: frame.conversation_id });
            setGeneration(null);
            setPartial("");
            submission.current = null;
            sessionStorage.removeItem(storageKey);
            await cache.invalidateQueries({ queryKey: key });
            await cache.invalidateQueries({
              queryKey: [path, token, "saved-generations"],
            });
          }
        }
      }
      if (!done)
        throw new Error(
          "Connection interrupted. Recover request status before retrying.",
        );
    } finally {
      reader.releaseLock();
      controller.current = null;
    }
  }
  const ask = useMutation({
    mutationFn: async (data: FormData) => {
      const payload = {
        question: field(data, "question"),
        conversation_id: selected || null,
        retrieval_mode: field(data, "retrieval_mode"),
        project_id: contextMode === "project" ? field(data, "project_id") : null,
        repository_id: contextMode === "repository" ? field(data, "repository_id") : null,
        document_ids: contextMode === "documents"
          ? data.getAll("document_ids").map(String)
          : [],
        allow_external: data.get("external") === "on",
      };
      const signature = JSON.stringify(payload);
      if (submission.current?.signature !== signature)
        submission.current = { signature, key: crypto.randomUUID() };
      const row = await request<NonNullable<typeof generation>>(
        requestPath,
        json("POST", {
          ...payload,
          submission_key: submission.current.key,
        }),
        token,
      );
      await cache.invalidateQueries({
        queryKey: [path, token, "saved-generations"],
      });
      if (row.status === "completed") {
        if (!row.conversation_id) throw new Error("Conversation was deleted");
        setGeneration(null);
        setPartial("");
        submission.current = null;
        sessionStorage.removeItem(storageKey);
        setSelected(row.conversation_id);
        setParams({ conversation: row.conversation_id });
        await cache.invalidateQueries({ queryKey: key });
        return;
      }
      if (row.status !== "queued") {
        setGeneration(row);
        setPartial(row.partial);
        throw new Error("Recover or explicitly retry the existing generation");
      }
      await consume(row, payload.allow_external);
    },
  });
  const recover = useMutation({
    mutationFn: async (retry: boolean) => {
      if (!generation) return;
      const row = await request<NonNullable<typeof generation>>(
        requestPath + "/" + generation.id,
        {},
        token,
      );
      setGeneration(row);
      setPartial(row.partial);
      if (row.status === "completed") {
        if (row.conversation_id) {
          setSelected(row.conversation_id);
          setParams({ conversation: row.conversation_id });
          await cache.invalidateQueries({ queryKey: key });
        }
        setGeneration(null);
        sessionStorage.removeItem(storageKey);
        return;
      }
      if (retry) {
        const next = await request<NonNullable<typeof generation>>(
          requestPath + "/" + row.id + "/retry",
          json("POST", { attempt: row.attempt, allow_external: retryConsent }),
          token,
        );
        await consume(next, retryConsent);
      } else if (row.status === "queued") await consume(row, retryConsent);
    },
  });
  async function cancelGeneration() {
    if (!generation) return;
    const row = await request<NonNullable<typeof generation>>(
      requestPath + "/" + generation.id + "/cancel",
      json("POST", { attempt: generation.attempt }),
      token,
    );
    setGeneration(row);
    controller.current?.abort();
    await cache.invalidateQueries({
      queryKey: [path, token, "saved-generations"],
    });
  }
  const erase = useMutation({
    mutationFn: async () => {
      if (generation)
        await request(requestPath + "/" + generation.id, json("DELETE"), token);
    },
    onSuccess: () => {
      controller.current?.abort();
      setGeneration(null);
      setPartial("");
      submission.current = null;
      sessionStorage.removeItem(storageKey);
      setErased(true);
      void cache.invalidateQueries({
        queryKey: [path, token, "saved-generations"],
      });
    },
  });
  const remove = useMutation({
    mutationFn: () =>
      request(path + "/conversations/" + selected, json("DELETE"), token),
    onSuccess: async () => {
      cache.removeQueries({ queryKey: [...key, selected] });
      setSelected("");
      setParams({});
      await cache.invalidateQueries({ queryKey: key, exact: true });
    },
  });
  const visibleHistory = (history.data ?? []).filter((item) =>
    item.title
      .toLocaleLowerCase()
      .includes(historySearch.trim().toLocaleLowerCase()),
  );
  const setSuggestedPrompt = (prompt: string) => {
    setDraft(prompt);
    composerRef.current?.focus();
    requestAnimationFrame(() => {
      if (composerRef.current) {
        composerRef.current.style.height = "auto";
        composerRef.current.style.height =
          Math.min(composerRef.current.scrollHeight, 220) + "px";
      }
    });
  };
  return (
    <div className="assistant-workspace">
      <div
        className="assistant-sidebar"
        role="region"
        aria-label="Conversation history"
      >
        <header className="assistant-sidebar-heading">
          <div>
            <small className="eyebrow">YOUR WORKSPACE</small>
            <h3>Conversations</h3>
          </div>
          <button
            type="button"
            className="assistant-new"
            aria-label="New conversation"
            disabled={ask.isPending || recover.isPending}
            onClick={() => {
              setSelected("");
              setParams({});
              setDraft("");
            }}
          >
            +
          </button>
        </header>
        {historyError != null && <ErrorNotice error={historyError} />}
        <label className="assistant-history-search">
          Search history
          <input
            type="search"
            value={historySearch}
            onChange={(event) => setHistorySearch(event.target.value)}
            placeholder="Search conversations"
          />
        </label>
        {history.isPending ? (
          <Loading />
        ) : history.error ? (
          <ErrorNotice error={history.error} retry={history.refetch} />
        ) : visibleHistory.length ? (
          <ul className="assistant-history-list">
            {visibleHistory.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  disabled={ask.isPending || recover.isPending}
                  onClick={() => {
                    setSelected(item.id);
                    setParams({ conversation: item.id });
                  }}
                  aria-pressed={selected === item.id}
                >
                  {item.title}
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="assistant-history-empty">
            {historySearch
              ? "No conversations match that search."
              : "Your conversations will appear here."}
          </p>
        )}
        {selected && (
          <button
            className="assistant-delete"
            type="button"
            disabled={remove.isPending || ask.isPending || recover.isPending}
            onClick={() => {
              if (window.confirm("Delete this conversation?")) remove.mutate();
            }}
          >
            Delete conversation
          </button>
        )}
        {remove.error && <ErrorNotice error={remove.error} />}
        <details className="assistant-saved-generations">
          <summary>Saved generations</summary>
          {savedGenerations.isPending ? (
            <Loading />
          ) : savedGenerations.error ? (
            <ErrorNotice
              error={savedGenerations.error}
              retry={savedGenerations.refetch}
            />
          ) : (
            <ul>
              {savedGenerations.data.map((row) => (
                <li key={row.id}>
                  <button
                    type="button"
                    disabled={
                      ask.isPending || recover.isPending || erase.isPending
                    }
                    onClick={() =>
                      void selectGeneration(row.id).catch(setHistoryError)
                    }
                  >
                    Recover generation {row.id.slice(0, 8)} · {row.status}
                    {row.content_removed ? " · data removed" : ""}
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div className="assistant-history-pages">
            <button
              type="button"
              disabled={generationOffset === 0 || savedGenerations.isFetching}
              onClick={() =>
                setGenerationOffset(Math.max(0, generationOffset - 30))
              }
            >
              Newer
            </button>
            <button
              type="button"
              disabled={
                (savedGenerations.data?.length ?? 0) < 30 ||
                savedGenerations.isFetching
              }
              onClick={() => setGenerationOffset(generationOffset + 30)}
            >
              Older
            </button>
          </div>
        </details>
      </div>
      <div className="assistant-main">
        <header className="assistant-main-heading">
          <div>
            <small className="eyebrow">DEV COLLAB AI</small>
            <h2>
              {selected
                ? (thread.data?.title ?? "Conversation")
                : "Developer assistant"}
            </h2>
            <p>
              {selected
                ? "Private conversation · workspace knowledge"
                : "Ask about debugging, refactoring or engineering knowledge."}
            </p>
          </div>
          <span className="assistant-demo-pill">
            {providerName === "demo"
              ? "Demo AI behavior"
              : providerName === "openai"
                ? "Configured OpenAI provider"
                : "Checking provider"}
          </span>
        </header>
        {!selected && !generation && (
          <div className="assistant-suggestions" aria-label="Suggested prompts">
            <span>Try asking</span>
            {[
              "Find likely causes for a failing test",
              "Review this change for security risks",
              "Summarize a workspace engineering decision",
            ].map((prompt) => (
              <button
                type="button"
                key={prompt}
                disabled={ask.isPending || recover.isPending}
                onClick={() => setSuggestedPrompt(prompt)}
              >
                {prompt}
              </button>
            ))}
          </div>
        )}
        <div className="assistant-thread">
          {selected && thread.isPending ? (
            <Loading />
          ) : thread.error ? (
            <ErrorNotice error={thread.error} retry={thread.refetch} />
          ) : (
            thread.data?.messages.map((message, index) => (
              <article className="assistant-message" key={index}>
                <div className="assistant-question">
                  <small>YOU ASKED</small>
                  <h3>{message.question}</h3>
                </div>
                <div className="assistant-answer">
                  <header>
                    <span>{message.provider} response</span>
                    <span>
                      {message.document_ids?.length
                        ? `${message.document_ids.length} selected documents`
                        : message.repository_id
                          ? (Array.isArray(repositories.data) ? repositories.data : []).find((repo) => repo.id === message.repository_id)?.slug ?? "Repository"
                          : message.project_id
                        ? (Array.isArray(projects.data) ? projects.data : []).find((project) => project.id === message.project_id)?.name ?? "Project"
                        : "Workspace"} · {message.retrieval_mode ?? "keyword"} retrieval
                    </span>
                  </header>
                  <SafeMarkdown body={message.answer} allowLinks={false} />
                  <h4>Sources</h4>
                  {message.sources.length === 0 ? (
                    <p>No supporting sources found.</p>
                  ) : (
                    message.sources.map((source, i) => (
                      <details key={source.id}>
                        <summary>
                          [{i + 1}] {source.title}
                          {source.first_line
                            ? " · lines " +
                              source.first_line +
                              "–" +
                              source.last_line
                            : ""}
                          {message.citations?.some(
                            (citation) => citation.number === i + 1 && citation.source_id === source.id,
                          ) ? " · cited" : ""}
                        </summary>
                        {source.commit && <small>Commit {source.commit}</small>}
                        <pre>{source.text}</pre>
                      </details>
                    ))
                  )}
                </div>
              </article>
            ))
          )}
          {!selected && !generation && (
            <div className="assistant-welcome">
              <span className="assistant-orb" aria-hidden="true">
                ✦
              </span>
              <h3>Build with context</h3>
              <p>
                Search workspace knowledge, ask a focused question, and inspect
                every source behind the response.
              </p>
              <small>
                This workspace uses a clearly labeled demo AI provider.
              </small>
            </div>
          )}
          {(ask.isPending || recover.isPending) && (
            <p className="assistant-generating" role="status">
              Generating {streamProvider || "assistant"} response…
            </p>
          )}
          {generation && (
            <section
              className="assistant-generation"
              aria-label="Current generation"
            >
              {generation.question && <h3>{generation.question}</h3>}
              {generation.retrieval_mode && (
                <small>
                  {generation.document_ids?.length
                    ? `${generation.document_ids.length} selected documents`
                    : generation.repository_id
                      ? "Repository context"
                      : generation.project_id
                        ? "Project context"
                        : "Workspace context"} · {generation.retrieval_mode} retrieval
                </small>
              )}
              <p>
                {generation.status} · attempt {generation.attempt}
              </p>
              <div
                className="generation-toolbar"
                role="group"
                aria-label="Generation controls"
              >
                <label>
                  <input
                    type="checkbox"
                    checked={retryConsent}
                    onChange={(event) => setRetryConsent(event.target.checked)}
                  />
                  Allow configured external AI processing when recovering or
                  retrying this request
                </label>
                <button
                  type="button"
                  onClick={() =>
                    void cancelGeneration().catch(() => recover.mutate(false))
                  }
                >
                  Cancel generation
                </button>
                <button
                  type="button"
                  disabled={ask.isPending || recover.isPending}
                  onClick={() => recover.mutate(false)}
                >
                  Recover response
                </button>
                <button
                  type="button"
                  disabled={ask.isPending || recover.isPending}
                  onClick={() => recover.mutate(true)}
                >
                  Retry stopped generation
                </button>
                <button
                  type="button"
                  disabled={erase.isPending}
                  onClick={() => {
                    if (
                      window.confirm(
                        "Remove saved request input and partial output? Completed answers remain in conversation history.",
                      )
                    )
                      erase.mutate();
                  }}
                >
                  Delete request data
                </button>
                <button
                  type="button"
                  disabled={ask.isPending || recover.isPending}
                  onClick={() => {
                    setGeneration(null);
                    setPartial("");
                    submission.current = null;
                    sessionStorage.removeItem(storageKey);
                  }}
                >
                  Dismiss generation
                </button>
              </div>
              <div
                className="generation-output"
                role="region"
                aria-label="Streaming answer"
                tabIndex={0}
              >
                <SafeMarkdown body={partial} allowLinks={false} />
              </div>
            </section>
          )}
          {recover.error && <ErrorNotice error={recover.error} />}
          {erase.error && <ErrorNotice error={erase.error} />}
          {erased && !generation && (
            <p role="status">
              Request data removed. Completed answers remain in conversation
              history.
            </p>
          )}
        </div>
        {ask.error && (
          <p className="assistant-recovery-hint">
            Recover the saved request after a network failure. Retrying a
            stopped attempt starts a new provider call.
          </p>
        )}
        <fieldset
          className="assistant-composer"
          disabled={recover.isPending || erase.isPending}
        >
          <Form
            submit={ask.isPending ? "Thinking…" : "Ask assistant"}
            className="assistant-composer-form"
            onSave={async (data) => {
              await ask.mutateAsync(data);
              setDraft("");
              if (composerRef.current)
                composerRef.current.style.height = "auto";
            }}
          >
            <label className="assistant-composer-question">
              Question
              <textarea
                aria-label="Question"
                ref={composerRef}
                name="question"
                value={draft}
                onChange={(event) => {
                  setDraft(event.target.value);
                  event.target.style.height = "auto";
                  event.target.style.height =
                    Math.min(event.target.scrollHeight, 220) + "px";
                }}
                onKeyDown={(event) => {
                  if (
                    event.key === "Enter" &&
                    !event.shiftKey &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
                placeholder="Ask about a bug, code path, or engineering decision…"
                required
                maxLength={2000}
                rows={1}
              />
            </label>
            <div className="assistant-composer-controls">
              <label>
                Knowledge retrieval
                <select name="retrieval_mode" value={retrievalMode} onChange={(event) => setRetrievalMode(event.target.value as typeof retrievalMode)}>
                  <option value="keyword">Keyword search</option>
                  <option value="vector" disabled={!vectorAvailable || contextMode === "documents"}>
                    Configured vectors (demo provider uses test vectors)
                  </option>
                  <option value="hybrid" disabled={!vectorAvailable || contextMode === "documents"}>
                    Keyword and vectors
                  </option>
                </select>
              </label>
              <label>
                Search context
                <select value={contextMode} onChange={(event) => {
                  const next = event.target.value as typeof contextMode;
                  setContextMode(next);
                  if (next === "documents") setRetrievalMode("keyword");
                }}>
                  <option value="workspace">Entire workspace</option>
                  <option value="project">Project</option>
                  <option value="repository">Repository</option>
                  <option value="documents">Selected documents</option>
                </select>
              </label>
              {contextMode === "project" && (
                <label>
                  Project
                  <select name="project_id" required defaultValue="">
                    <option value="">Choose a project</option>
                    {(Array.isArray(projects.data) ? projects.data : []).map((project) => (
                      <option key={project.id} value={project.id}>{project.name}</option>
                    ))}
                  </select>
                </label>
              )}
              {contextMode === "repository" && (
                <label>
                  Repository
                  <select name="repository_id" required defaultValue="">
                    <option value="">Choose a repository</option>
                    {(Array.isArray(repositories.data) ? repositories.data : []).map((repo) => (
                      <option key={repo.id} value={repo.id}>{repo.slug}</option>
                    ))}
                  </select>
                </label>
              )}
              {contextMode === "documents" && (
                <label>
                  Select up to 10 recent documents
                  <select name="document_ids" multiple required size={4}>
                    {(Array.isArray(documents.data) ? documents.data : []).map((doc) => (
                      <option key={doc.id} value={doc.id}>{doc.title}</option>
                    ))}
                  </select>
                </label>
              )}
              <span className="assistant-key-hint">
                Project context searches its documents and linked repositories. Repository and document contexts search only the selected sources.
              </span>
              {projects.error && (
                <ErrorNotice error={projects.error} retry={projects.refetch} />
              )}
              {repositories.error && <ErrorNotice error={repositories.error} retry={repositories.refetch} />}
              {documents.error && <ErrorNotice error={documents.error} retry={documents.refetch} />}
              <label className="assistant-consent">
                <input name="external" type="checkbox" />
                Allow this question, recent conversation and retrieved passages
                to be sent to the configured external AI provider
              </label>
              <span className="assistant-key-hint">
                Enter to send · Shift+Enter for a new line
              </span>
            </div>
          </Form>
        </fieldset>
      </div>
    </div>
  );
}

function Knowledge({ path, token }: Props) {
  const [params, setParams] = useSearchParams();
  const docId = params.get("document");
  const projectId = params.get("project") ?? "";
  const libraryParams = { view: "knowledge", ...(projectId ? { project: projectId } : {}) };
  const cache = useQueryClient(),
    [draftPreview, setDraftPreview] = useState<{ editorKey: string; body: string } | null>(null),
    [search, setSearch] = useState("");
  const [projectSelection, setProjectSelection] = useState<{ formKey: string; value: string } | null>(null);
  const key = [path, token, "knowledge"];
  const projects = useQuery({
    queryKey: [path, token, "knowledge-projects"],
    queryFn: () =>
      request<{ id: string; name: string }[]>(
        path.replace(/\/intel$/, "/projects"),
        {},
        token,
      ),
  });
  const documents = useQuery({
    queryKey: [...key, "list", projectId],
    queryFn: () => request<Document[]>(path + "/knowledge" + (projectId ? "?project_id=" + encodeURIComponent(projectId) : ""), {}, token),
  });
  const document = useQuery({
    queryKey: [...key, docId],
    enabled: !!docId,
    queryFn: () => request<Document>(path + "/knowledge/" + docId, {}, token),
  });
  const selected = docId ? document.data : undefined;
  const associatedProject = selected ? selected.project_id ?? "" : projectId;
  const editorKey = selected ? selected.id + ":" + selected.version : "new";
  const formKey = editorKey + ":" + projectId;
  const selectedProject = projectSelection?.formKey === formKey ? projectSelection.value : associatedProject;
  const preview = draftPreview?.editorKey === editorKey ? draftPreview.body : selected?.body ?? "";
  const save = useMutation({
    mutationFn: ({
      data,
      archive = false,
    }: {
      data: FormData;
      archive?: boolean;
    }) => {
      const body = {
        project_id: field(data, "project_id") || null,
        title: field(data, "title"),
        body: String(data.get("body") ?? ""),
        tags: field(data, "tags")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      };
      return request<Document>(
        path + "/knowledge" + (selected ? "/" + selected.id : ""),
        json(
          selected ? "PUT" : "POST",
          selected
            ? { ...body, version: selected.version, archived: archive }
            : body,
        ),
        token,
      );
    },
    onSuccess: async (saved, { archive }) => {
      setDraftPreview(null);
      setProjectSelection(null);
      if (!docId || archive || (projectId && saved.project_id !== projectId)) {
        setParams(libraryParams);
      } else {
        cache.setQueryData([...key, saved.id], saved);
      }
      await Promise.all([
        cache.invalidateQueries({ queryKey: key }),
        cache.invalidateQueries({
          queryKey: [path, token, "document-history"],
        }),
      ]);
    },
  });
  const visibleDocuments = documents.data?.filter((doc) =>
    [doc.title, doc.author_name ?? "", ...doc.tags]
      .join(" ")
      .toLocaleLowerCase()
      .includes(search.trim().toLocaleLowerCase()),
  );
  if (docId && document.isPending) return <Loading />;
  if (document.error)
    return <ErrorNotice error={document.error} retry={document.refetch} />;
  return (
    <div className="knowledge-workspace">
      <header className="knowledge-workspace-header">
        <div>
          <span className="eyebrow">KNOWLEDGE / WORKSPACE</span>
          <h3>Knowledge documents</h3>
          {projectId ? (
            <p>Project: {projects.data?.find(project => project.id === projectId)?.name ?? "Selected project"} · <button type="button" disabled={save.isPending} onClick={() => {
              setDraftPreview(null);
              setProjectSelection(null);
              setParams({ view: "knowledge" });
            }}>All documents</button></p>
          ) : <p>Keep project knowledge readable, linked and versioned.</p>}
        </div>
        <button
          disabled={save.isPending}
          onClick={() => {
            setDraftPreview(null);
            setProjectSelection(null);
            setParams(libraryParams);
          }}
        >
          New document
        </button>
      </header>
      <div className="knowledge-workspace-grid">
        <aside className="knowledge-library" aria-label="Document navigation">
          <label className="knowledge-search">
            Search documents
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Title, author or tag"
            />
          </label>
          {documents.isPending ? (
            <Loading />
          ) : documents.error ? (
            <ErrorNotice error={documents.error} retry={documents.refetch} />
          ) : documents.data.length ? visibleDocuments?.length ? (
            <ul className="knowledge-document-list">
              {visibleDocuments.map((doc) => (
                <li key={doc.id}>
                  <button
                    className={selected?.id === doc.id ? "knowledge-document-link is-selected" : "knowledge-document-link"}
                    aria-label={doc.title}
                    aria-current={selected?.id === doc.id ? "page" : undefined}
                    disabled={save.isPending}
                    onClick={() => {
                      if (doc.id === docId) return;
                      setDraftPreview(null);
                      setProjectSelection(null);
                      setParams({ ...libraryParams, document: doc.id }, { replace: true });
                    }}
                  >
                    <strong>{doc.title}</strong>
                    <small>v{doc.version} · {doc.author_name ?? "Unknown author"}</small>
                    <time dateTime={doc.updated_at}>{new Date(doc.updated_at).toLocaleDateString()}</time>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="knowledge-empty">No documents match that search.</p>
          ) : (
            <p className="knowledge-empty">No knowledge documents yet. Create one to start this workspace.</p>
          )}
        </aside>
        <section className="knowledge-editor-pane" aria-label="Knowledge document editor">
          <div className="knowledge-editor-heading">
            <div>
              <span className="eyebrow">{selected ? "DOCUMENT EDITOR" : "NEW DOCUMENT"}</span>
              <h4>{selected?.title ?? "Start a document"}</h4>
            </div>
            <span>{selected ? `Version ${selected.version}` : "Workspace draft"}</span>
          </div>
          <Form
        className="knowledge-editor-form"
        key={formKey}
        submit={selected ? "Save document" : "Create document"}
        onSave={async (data) => {
          await save.mutateAsync({ data });
        }}
      >
        <label>
          Document title
          <input
            name="title"
            required
            maxLength={180}
            defaultValue={selected?.title ?? ""}
          />
        </label>
        <label>
          Document tags
          <input
            name="tags"
            defaultValue={selected?.tags.join(", ") ?? ""}
            placeholder="Comma separated"
          />
        </label>
        <label>
          Associated project
          <select name="project_id" value={selectedProject} onChange={event =>
            setProjectSelection({ formKey, value: event.target.value })}>
            <option value="">Workspace document</option>
            {selectedProject &&
              !projects.data?.some((p) => p.id === selectedProject) && (
                <option value={selectedProject}>
                  Current linked project
                </option>
              )}
            {projects.data?.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
        </label>
        {projects.error && (
          <ErrorNotice error={projects.error} retry={projects.refetch} />
        )}
        <label>
          Markdown content
          <textarea
            name="body"
            required
            maxLength={30000}
            defaultValue={selected?.body ?? ""}
            className="knowledge-markdown-editor"
            onChange={(e) => setDraftPreview({ editorKey, body: e.target.value })}
          />
        </label>
      </Form>
      <section className="knowledge-preview" aria-label="Markdown preview">
        <div className="knowledge-preview-heading"><h4>Preview</h4><span>Markdown · safe rendering</span></div>
        <SafeMarkdown body={preview} />
      </section>
      {selected && (
        <div className="knowledge-document-actions">
        <button
          disabled={save.isPending}
          onClick={() => {
            if (window.confirm("Archive this document?")) {
              const data = new FormData();
              data.set("project_id", selected.project_id ?? "");
              data.set("title", selected.title);
              data.set("body", selected.body);
              data.set("tags", selected.tags.join(","));
              save.mutate({ data, archive: true });
            }
          }}
        >
          Archive document
        </button>
        </div>
      )}
      {selected && (
        <DocumentHistory
          key={selected.id + selected.version}
          path={path}
          token={token}
          documentId={selected.id}
        />
      )}
      {save.error && <ErrorNotice error={save.error} />}
        </section>
      </div>
    </div>
  );
}

interface Revision {
  version: number;
  title: string;
  body?: string;
  tags?: string[];
  editor_name: string;
  recorded_at: string;
  archived: boolean;
}
function DocumentHistory({
  path,
  token,
  documentId,
}: Props & { documentId: string }) {
  const [offset, setOffset] = useState(0),
    [version, setVersion] = useState(0);
  const history = useQuery({
    queryKey: [path, token, "document-history", documentId, offset],
    queryFn: () =>
      request<Revision[]>(
        path + "/knowledge/" + documentId + "/history?offset=" + offset,
        {},
        token,
      ),
  });
  const revision = useQuery({
    queryKey: [path, token, "document-revision", documentId, version],
    enabled: version > 0,
    queryFn: () =>
      request<Revision>(
        path + "/knowledge/" + documentId + "/history/" + version,
        {},
        token,
      ),
  });
  return (
    <section aria-label="Document version history">
      <h2>Version history</h2>
      <p>
        Read-only snapshots. Historical versions do not participate in current
        retrieval.
      </p>
      {history.isPending ? (
        <Loading />
      ) : history.error ? (
        <ErrorNotice error={history.error} retry={history.refetch} />
      ) : (
        <ul>
          {history.data.map((row) => (
            <li key={row.version}>
              <button onClick={() => setVersion(row.version)}>
                Inspect version {row.version}
              </button>
              {" · " +
                row.editor_name +
                " · " +
                new Date(row.recorded_at).toLocaleString() +
                (row.archived ? " · archived" : "")}
            </li>
          ))}
        </ul>
      )}
      <button
        disabled={offset === 0 || history.isFetching}
        onClick={() => setOffset(Math.max(0, offset - 30))}
      >
        Newer versions
      </button>
      <button
        disabled={(history.data?.length ?? 0) < 30 || history.isFetching}
        onClick={() => setOffset(offset + 30)}
      >
        Older versions
      </button>
      {version > 0 &&
        (revision.isPending ? (
          <Loading />
        ) : revision.error ? (
          <ErrorNotice error={revision.error} retry={revision.refetch} />
        ) : (
          <article aria-label={"Document version " + version}>
            <h3>
              {revision.data.title} · version {version}
            </h3>
            <SafeMarkdown body={revision.data.body ?? ""} />
          </article>
        ))}
    </section>
  );
}
