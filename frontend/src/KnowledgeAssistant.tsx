import { useState, useEffect, useRef } from "react";
import { useSearchParams } from "react-router-dom";
import { ToolsPanel } from "./ToolsPanel";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { request, json, streamRequest } from "./api";
import { Form, field, Loading, ErrorNotice } from "./ui";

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
  question: string;
  answer: string;
  provider: string;
  sources: Source[];
}
interface Thread {
  id: string;
  title: string;
  messages: Message[];
}

export function SafeMarkdown({ body }: { body: string }) {
  return (
    <div className="markdown">
      <Markdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        disallowedElements={["img"]}
        components={{
          a: (props) => (
            <a {...props} target="_blank" rel="noreferrer noopener" />
          ),
        }}
      >
        {body}
      </Markdown>
    </div>
  );
}

export function KnowledgeAssistant({ path, token }: Props) {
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
      <ToolsPanel path={path} token={token} />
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
}: Props & { vectorAvailable?: boolean }) {
  const [params, setParams] = useSearchParams();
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
  return (
    <div className="panel">
      <h3>Conversations</h3>
      {historyError != null && <ErrorNotice error={historyError} />}
      <details>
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
        <button
          disabled={generationOffset === 0 || savedGenerations.isFetching}
          onClick={() =>
            setGenerationOffset(Math.max(0, generationOffset - 30))
          }
        >
          Newer generations
        </button>
        <button
          disabled={
            (savedGenerations.data?.length ?? 0) < 30 ||
            savedGenerations.isFetching
          }
          onClick={() => setGenerationOffset(generationOffset + 30)}
        >
          Older generations
        </button>
      </details>

      {(ask.isPending || recover.isPending) && (
        <p role="status">
          Generating {streamProvider || "assistant"} response…
        </p>
      )}
      {generation && (
        <section aria-label="Current generation">
          {generation.question && <h4>{generation.question}</h4>}
          {generation.retrieval_mode && (
            <small>{generation.retrieval_mode} retrieval</small>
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
              onClick={() =>
                void cancelGeneration().catch(() => recover.mutate(false))
              }
            >
              Cancel generation
            </button>
            <button
              disabled={ask.isPending || recover.isPending}
              onClick={() => recover.mutate(false)}
            >
              Recover response
            </button>
            <button
              disabled={ask.isPending || recover.isPending}
              onClick={() => recover.mutate(true)}
            >
              Retry stopped generation
            </button>
            <button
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
            <SafeMarkdown body={partial} />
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

      <button
        disabled={ask.isPending || recover.isPending}
        onClick={() => {
          setSelected("");
          setParams({});
        }}
      >
        New conversation
      </button>
      {history.isPending ? (
        <Loading />
      ) : history.error ? (
        <ErrorNotice error={history.error} retry={history.refetch} />
      ) : (
        <ul>
          {history.data.map((item) => (
            <li key={item.id}>
              <button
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
      )}
      {selected && (
        <button
          disabled={remove.isPending || ask.isPending || recover.isPending}
          onClick={() => {
            if (window.confirm("Delete this conversation?")) remove.mutate();
          }}
        >
          Delete conversation
        </button>
      )}
      {remove.error && <ErrorNotice error={remove.error} />}
      {selected && thread.isPending ? (
        <Loading />
      ) : thread.error ? (
        <ErrorNotice error={thread.error} retry={thread.refetch} />
      ) : (
        thread.data?.messages.map((message, index) => (
          <article key={index}>
            <h3>{message.question}</h3>
            <small>{message.provider} response</small>
            <small>{message.retrieval_mode ?? "keyword"} retrieval</small>
            <SafeMarkdown body={message.answer} />
            <h4>Sources</h4>
            {message.sources.length === 0 ? (
              <p>No supporting sources found.</p>
            ) : (
              message.sources.map((source, i) => (
                <details key={source.id}>
                  <summary>
                    [{i + 1}] {source.title}
                    {source.first_line
                      ? " · lines " + source.first_line + "–" + source.last_line
                      : ""}
                  </summary>
                  {source.commit && <small>Commit {source.commit}</small>}
                  <pre>{source.text}</pre>
                </details>
              ))
            )}
          </article>
        ))
      )}
      {!selected && (
        <p>
          Ask about debugging, refactoring or engineering knowledge. Demo mode
          quotes matching workspace passages.
        </p>
      )}
      <fieldset disabled={recover.isPending || erase.isPending}>
        <Form
          submit="Ask assistant"
          onSave={async (data) => {
            await ask.mutateAsync(data);
          }}
        >
          <label>
            Retrieval mode
            <select name="retrieval_mode" defaultValue="keyword">
              <option value="keyword">Keyword sources</option>
              <option value="vector" disabled={!vectorAvailable}>
                Configured vectors (demo provider uses test vectors)
              </option>
            </select>
          </label>
          <label>
            Question
            <textarea name="question" required maxLength={2000} />
          </label>
          <label className="check">
            <input name="external" type="checkbox" />
            Allow this question, recent conversation and retrieved passages to
            be sent to the configured external AI provider
          </label>
        </Form>
      </fieldset>
      {ask.error && (
        <p>
          Recover the saved request after a network failure. Retrying a stopped
          attempt starts a new provider call.
        </p>
      )}
    </div>
  );
}

function Knowledge({ path, token }: Props) {
  const [params, setParams] = useSearchParams();
  const docId = params.get("document");
  const cache = useQueryClient(),
    [selected, setSelected] = useState<Document | null>(null),
    [preview, setPreview] = useState("");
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
    queryKey: key,
    queryFn: () => request<Document[]>(path + "/knowledge", {}, token),
  });
  const document = useQuery({
    queryKey: [...key, docId],
    enabled: !!docId,
    queryFn: () => request<Document>(path + "/knowledge/" + docId, {}, token),
  });
  useEffect(() => {
    if (document.data) {
      setSelected(document.data);
      setPreview(document.data.body);
    }
  }, [document.data]);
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
      return request(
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
    onSuccess: async () => {
      setSelected(null);
      setPreview("");
      setParams({ view: "knowledge" });
      await Promise.all([
        cache.invalidateQueries({ queryKey: key }),
        cache.invalidateQueries({
          queryKey: [path, token, "document-history"],
        }),
      ]);
    },
  });
  if (docId && document.isPending) return <Loading />;
  if (document.error)
    return <ErrorNotice error={document.error} retry={document.refetch} />;
  return (
    <div className="panel">
      <h3>Knowledge documents</h3>
      <button
        disabled={save.isPending}
        onClick={() => {
          setSelected(null);
          setPreview("");
          setParams({ view: "knowledge" });
        }}
      >
        New document
      </button>
      {documents.isPending ? (
        <Loading />
      ) : documents.error ? (
        <ErrorNotice error={documents.error} retry={documents.refetch} />
      ) : documents.data.length ? (
        <ul>
          {documents.data.map((doc) => (
            <li key={doc.id}>
              <button
                disabled={save.isPending}
                onClick={() => {
                  setSelected(doc);
                  setPreview(doc.body);
                }}
              >
                {doc.title}
              </button>{" "}
              · version {doc.version} · {doc.author_name ?? "Unknown author"} ·{" "}
              {new Date(doc.updated_at).toLocaleString()}
            </li>
          ))}
        </ul>
      ) : (
        <p>No knowledge documents yet.</p>
      )}
      <Form
        key={selected ? selected.id + ":" + selected.version : "new"}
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
          <select name="project_id" defaultValue={selected?.project_id ?? ""}>
            <option value="">Workspace document</option>
            {selected?.project_id &&
              !projects.data?.some((p) => p.id === selected.project_id) && (
                <option value={selected.project_id}>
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
            onChange={(e) => setPreview(e.target.value)}
          />
        </label>
      </Form>
      <h4>Preview</h4>
      <SafeMarkdown body={preview} />
      {selected && (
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
      <h4>Version history</h4>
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
            <h5>
              {revision.data.title} · version {version}
            </h5>
            <SafeMarkdown body={revision.data.body ?? ""} />
          </article>
        ))}
    </section>
  );
}
