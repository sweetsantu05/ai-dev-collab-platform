import { useState, useRef, useEffect, lazy, Suspense } from "react";
import { useSearchParams } from "react-router-dom";
const KnowledgeAssistant = lazy(() =>
  import("./KnowledgeAssistant").then((module) => ({
    default: module.KnowledgeAssistant,
  })),
);
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { request, json } from "./api";
import type { ReviewIssueDraft } from "./ToolsPanel";
import "./styles/review-premium.css";
export function IntelPanel({
  workspaceId,
  accessToken,
}: {
  workspaceId: string;
  accessToken: string;
}) {
  const [params, setParams] = useSearchParams();
  const selectedReview = params.get("review");
  const path = "/workspaces/" + workspaceId + "/intel",
    cache = useQueryClient();
  const [code, setCode] = useState("");
  const [reviewDraft, setReviewDraft] = useState<ReviewIssueDraft | null>(null);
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
  const toolCapability = useQuery({
    queryKey: [path, accessToken, "tool-capability"],
    queryFn: () => request<{can_draft: boolean}>(path + "/tools", {}, accessToken),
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
  useEffect(() => {
    if (!selectedReview && reviews.data?.length) {
      const latest = reviews.data[0].id;
      setParams((current) => {
        if (current.has("review")) return current;
        const next = new URLSearchParams(current);
        next.set("review", latest);
        return next;
      }, { replace: true });
    }
  }, [selectedReview, reviews.data, setParams]);
  const submit = useMutation({
    mutationFn: () => {
      const payload = { language, code, context, allow_external: consent };
      const signature = JSON.stringify(payload);
      if (identity.current?.signature !== signature)
        identity.current = { signature, key: crypto.randomUUID() };
      return request<{ id: string }>(
        path + "/reviews",
        json("POST", { ...payload, submission_key: identity.current.key }),
        accessToken,
      );
    },
    onSuccess: (created: { id: string }) => {
      identity.current = null;
      setParams((current) => {
        const next = new URLSearchParams(current);
        next.set("review", created.id);
        return next;
      }, { replace: true });
      return cache.invalidateQueries({ queryKey: [path, "reviews"] });
    },
  });
  return (
    <section>
      <h1>AI studio</h1>
      <Suspense fallback={<p role="status">Loading knowledge tools…</p>}>
        <KnowledgeAssistant path={path} token={accessToken} reviewDraft={reviewDraft} />
      </Suspense>
      <section
        className="review-workspace"
        aria-labelledby="review-workspace-title"
      >
        <header className="review-workspace-header">
          <div>
            <span className="eyebrow">INTELLIGENCE / CODE REVIEW</span>
            <h2 id="review-workspace-title">AI code reviews</h2>
            <p>
              {capabilities.data?.provider === "demo"
                ? "Demo provider produces deterministic observations."
                : capabilities.data
                  ? "Configured provider: " + capabilities.data.provider + " · " + capabilities.data.model
                  : "Loading provider status…"} Submitted code is never executed.
            </p>
          </div>
          <span className="review-provider-pill">
            {capabilities.data?.provider ?? "Checking provider"}
          </span>
        </header>
        <div className="review-workspace-grid">
          <section className="review-composer-pane" aria-label="Submit code for review">
            <div className="review-pane-heading">
              <span className="eyebrow">NEW REVIEW</span>
              <span className="review-limit">Up to 30,000 characters</span>
            </div>
            <form
              className="review-composer"
              onSubmit={(e) => {
                e.preventDefault();
                if (!submit.isPending) submit.mutate();
              }}
            >
              <label>
                Review language
                <select value={language} disabled={submit.isPending} onChange={(event) => setLanguage(event.target.value)}>
                  {["python", "javascript", "typescript", "go", "rust", "java", "sql", "other"].map((value) => <option key={value} value={value}>{value}</option>)}
                </select>
              </label>
              <label>
                {language === "python" ? "Python source" : "Source code"}
                <textarea required maxLength={30000} value={code} onChange={(e) => setCode(e.target.value)} placeholder="Paste a focused code sample for review…" />
              </label>
              <label>
                Review context
                <textarea maxLength={1500} value={context} disabled={submit.isPending} onChange={(event) => setContext(event.target.value)} />
              </label>
              <label>
                <input type="checkbox" checked={consent} disabled={submit.isPending} onChange={(event) => setConsent(event.target.checked)} />
                Allow this source and context to be sent to the configured external review provider
              </label>
              <button disabled={submit.isPending}>{submit.isPending ? "Submitting review…" : "Submit review"}</button>
            </form>
            {submit.error && (
              <p className="review-error" role="alert">
                {submit.error.message}
              </p>
            )}
          </section>
          <section className="review-results-pane" aria-label="Review history and results">
            <div className="review-pane-heading">
              <div>
                <span className="eyebrow">RECENT ACTIVITY</span>
                <h3>Review history</h3>
              </div>
              <span className="review-count">{reviews.data?.length ?? "—"}</span>
            </div>
            {reviews.error && <p role="alert">{reviews.error.message}</p>}
            {reviews.isLoading && <p role="status">Loading review history…</p>}
            {reviews.data?.length === 0 && (
              <p className="review-empty">
                Submitted reviews will appear here with their findings and job status.
              </p>
            )}
            {!!reviews.data?.length && (
              <nav className="review-history" aria-label="Recent code reviews">
                {reviews.data.map((review) => (
                  <button
                    key={review.id}
                    type="button"
                    className={selectedReview === review.id ? "review-history-item is-selected" : "review-history-item"}
                    aria-pressed={selectedReview === review.id}
                    onClick={() => setParams((current) => {
                      const next = new URLSearchParams(current);
                      next.set("review", review.id);
                      return next;
                    }, { replace: true })}
                  >
                    <span className="review-history-mark" aria-hidden="true">
                      {review.status === "completed" ? "✓" : review.status === "failed" ? "!" : "·"}
                    </span>
                    <span className="review-history-copy">
                      <strong>{review.provider} review</strong>
                      <small>{review.id.slice(0, 8)}</small>
                    </span>
                    <span className={`review-state review-state-${review.status}`}>
                      {review.status}
                    </span>
                  </button>
                ))}
              </nav>
            )}
            {selectedReview ? (
              <section className="review-selected" aria-label="Selected review">
                <Review
                  key={selectedReview}
                  path={path + "/reviews/" + selectedReview}
                  token={accessToken}
                  canDraft={toolCapability.data?.can_draft === true}
                  onDraft={(finding) => setReviewDraft({
                    id: crypto.randomUUID(),
                    title: finding.title,
                    description: `Review finding ${selectedReview}\nSeverity: ${finding.severity}\n\n${finding.description}\n\nObserved evidence:\n${finding.evidence}\n\nSuggested remediation:\n${finding.remediation}`,
                  })}
                />
              </section>
            ) : !!reviews.data?.length ? (
              <p className="review-selection-hint">Choose a review to inspect its findings.</p>
            ) : null}
          </section>
        </div>
      </section>
    </section>
  );
}

interface Finding {
  title: string;
  severity: string;
  category?: string;
  confidence?: string;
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
function Review({ path, token, canDraft, onDraft }: { path: string; token: string; canDraft: boolean; onDraft: (finding: Finding) => void }) {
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
  const findings = q.data.findings ?? [];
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
      {q.data.status === "completed" && findings.length === 0 && (
        <p>
          No observations were returned by this provider. This limited review
          cannot establish code safety.
        </p>
      )}
      {findings.map((f, index) =>
        !severity || severity === f.severity ? (
          <article key={index}>
            <h3>{f.title}</h3>
            <p>
              {f.severity} · {f.status}
              {f.category ? " · " + f.category : ""}
              {f.confidence ? " · " + f.confidence + " confidence" : ""}
              {f.line ? " · Line " + f.line : ""}
            </p>
            <p>{f.description}</p>
            <h4>Observed evidence</h4>
            <pre>{f.evidence}</pre>
            <h4>Suggested remediation</h4>
            <p>{f.remediation}</p>
            {canDraft && (
              <button type="button" onClick={() => onDraft(f)}>
                Prepare issue draft
              </button>
            )}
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
