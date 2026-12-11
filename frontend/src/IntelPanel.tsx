import { useState, useRef, lazy, Suspense } from "react";
import { useSearchParams } from "react-router-dom";
const KnowledgeAssistant = lazy(() =>
  import("./KnowledgeAssistant").then((module) => ({
    default: module.KnowledgeAssistant,
  })),
);
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { request, json } from "./api";
export function IntelPanel({
  workspaceId,
  accessToken,
}: {
  workspaceId: string;
  accessToken: string;
}) {
  const [params] = useSearchParams();
  const selectedReview = params.get("review");
  const path = "/workspaces/" + workspaceId + "/intel",
    cache = useQueryClient();
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState("python"),
    [context, setContext] = useState(""),
    [consent, setConsent] = useState(false);
  const identity = useRef<{ signature: string; key: string } | null>(null);
  const capabilities = useQuery({
    queryKey: [path, accessToken, "review-capabilities"],
    queryFn: () =>
      request<{ provider: string; model: string }>(
        path + "/capabilities",
        {},
        accessToken,
      ),
  });
  const reviews = useQuery({
    queryKey: [path, "reviews"],
    queryFn: () =>
      request<{ id: string; status: string; provider: string }[]>(
        path + "/reviews",
        {},
        accessToken,
      ),
    refetchInterval: 3000,
  });
  const submit = useMutation({
    mutationFn: () => {
      const payload = { language, code, context, allow_external: consent };
      const signature = JSON.stringify(payload);
      if (identity.current?.signature !== signature)
        identity.current = { signature, key: crypto.randomUUID() };
      return request(
        path + "/reviews",
        json("POST", { ...payload, submission_key: identity.current.key }),
        accessToken,
      );
    },
    onSuccess: () => {
      identity.current = null;
      return cache.invalidateQueries({ queryKey: [path, "reviews"] });
    },
  });
  return (
    <section>
      <h1>AI studio</h1>
      <Suspense fallback={<p role="status">Loading knowledge tools…</p>}>
        <KnowledgeAssistant path={path} token={accessToken} />
      </Suspense>
      <h2>AI code reviews</h2>
      <p>
        {capabilities.data?.provider === "demo"
          ? "Demo provider produces deterministic observations."
          : capabilities.data
            ? "Configured provider: " +
              capabilities.data.provider +
              " · " +
              capabilities.data.model
            : "Loading provider status…"}{" "}
        Submitted code is never executed.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!submit.isPending) submit.mutate();
        }}
      >
        <label>
          Review language
          <select
            value={language}
            disabled={submit.isPending}
            onChange={(event) => setLanguage(event.target.value)}
          >
            {[
              "python",
              "javascript",
              "typescript",
              "go",
              "rust",
              "java",
              "sql",
              "other",
            ].map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        <label>
          {language === "python" ? "Python source" : "Source code"}
          <textarea
            required
            maxLength={30000}
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
        </label>
        <label>
          Review context
          <textarea
            maxLength={1500}
            value={context}
            disabled={submit.isPending}
            onChange={(event) => setContext(event.target.value)}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={consent}
            disabled={submit.isPending}
            onChange={(event) => setConsent(event.target.checked)}
          />
          Allow this source and context to be sent to the configured external
          review provider
        </label>
        <button disabled={submit.isPending}>Submit review</button>
      </form>
      {submit.error && <p role="alert">{submit.error.message}</p>}
      {reviews.error && <p role="alert">{reviews.error.message}</p>}
      {selectedReview && (
        <section>
          <h2>Selected review</h2>
          <Review
            path={path + "/reviews/" + selectedReview}
            token={accessToken}
          />
        </section>
      )}
      {reviews.data
        ?.filter((r) => r.id !== selectedReview)
        .map((r) => (
          <article key={r.id}>
            <p>
              {r.provider} · {r.status}
            </p>
            <Review path={path + "/reviews/" + r.id} token={accessToken} />
          </article>
        ))}
    </section>
  );
}

interface Finding {
  title: string;
  severity: string;
  description: string;
  evidence: string;
  line: number | null;
  remediation: string;
  status: string;
}
interface ReviewResult {
  provider?: string;
  findings: Finding[];
  version: number;
  status: string;
  error: string | null;
}
function Review({ path, token }: { path: string; token: string }) {
  const cache = useQueryClient();
  const [severity, setSeverity] = useState("");
  const [consent, setConsent] = useState(false),
    [clipboard, setClipboard] = useState("");
  const q = useQuery({
    queryKey: [path],
    queryFn: () => request<ReviewResult>(path, {}, token),
    refetchInterval: (query) =>
      ["queued", "running"].includes(query.state.data?.status ?? "")
        ? 2000
        : false,
  });
  const update = useMutation({
    mutationFn: ({ index, status }: { index: number; status: string }) =>
      request(
        path + "/findings/" + index,
        json("PATCH", { version: q.data!.version, status }),
        token,
      ),
    onSuccess: () => cache.invalidateQueries({ queryKey: [path] }),
  });
  const job = useMutation({
    mutationFn: (action: "retry" | "cancel") =>
      request(
        path + "/" + action,
        json(
          "POST",
          action === "retry"
            ? { version: q.data!.version, allow_external: consent }
            : { version: q.data!.version },
        ),
        token,
      ),
    onSuccess: async () => {
      await cache.invalidateQueries({ queryKey: [path] });
      await cache.invalidateQueries({
        queryKey: [path.split("/reviews/")[0], "reviews"],
      });
    },
  });
  if (q.error)
    return (
      <p role="alert">
        {q.error.message} <button onClick={() => q.refetch()}>Retry</button>
      </p>
    );
  if (!q.data) return <p role="status">Loading results…</p>;
  return (
    <div>
      <p>Job status: {q.data.status}</p>
      {["queued", "running"].includes(q.data.status) && (
        <button disabled={job.isPending} onClick={() => job.mutate("cancel")}>
          Cancel review
        </button>
      )}
      {["failed", "cancelled"].includes(q.data.status) && (
        <div>
          <label>
            <input
              type="checkbox"
              checked={consent}
              onChange={(event) => setConsent(event.target.checked)}
            />
            Allow external processing for this review retry
          </label>
          <button disabled={job.isPending} onClick={() => job.mutate("retry")}>
            Retry review
          </button>
        </div>
      )}
      {job.error && <p role="alert">{job.error.message}</p>}
      {q.data.error && <p role="alert">{q.data.error}</p>}
      <label>
        Severity filter
        <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
          <option value="">All severities</option>
          {["critical", "high", "medium", "low", "informational"].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </label>
      {clipboard && <p role="status">{clipboard}</p>}
      {update.error && <p role="alert">{update.error.message}</p>}
      {q.data.status === "completed" && q.data.findings.length === 0 && (
        <p>
          No observations were returned by this provider. This limited review
          cannot establish code safety.
        </p>
      )}
      {q.data.findings.map((f, index) =>
        !severity || severity === f.severity ? (
          <article key={index}>
            <h3>{f.title}</h3>
            <p>
              {f.severity} · {f.status}
              {f.line ? " · Line " + f.line : ""}
            </p>
            <p>{f.description}</p>
            <pre>{f.evidence}</pre>
            <p>{f.remediation}</p>
            <button
              onClick={async () => {
                try {
                  if (!navigator.clipboard) throw new Error("Clipboard unavailable");
                  await navigator.clipboard.writeText(f.remediation);
                  setClipboard("Remediation copied");
                } catch {
                  setClipboard("Clipboard unavailable; select and copy the remediation text");
                }
              }}
            >
              Copy remediation
            </button>
            <button
              disabled={update.isPending}
              onClick={() =>
                update.mutate({
                  index,
                  status: f.status === "resolved" ? "open" : "resolved",
                })
              }
            >
              {f.status === "resolved" ? "Reopen" : "Resolve"}
            </button>{" "}
            <button
              disabled={update.isPending}
              onClick={() => update.mutate({ index, status: "dismissed" })}
            >
              Dismiss
            </button>
          </article>
        ) : null,
      )}
    </div>
  );
}
