import { useState, lazy, Suspense } from "react";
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
    mutationFn: () =>
      request(
        path + "/reviews",
        json("POST", {
          language: "python",
          code,
          submission_key: crypto.randomUUID(),
        }),
        accessToken,
      ),
    onSuccess: () => cache.invalidateQueries({ queryKey: [path, "reviews"] }),
  });
  return (
    <section><h1>AI studio</h1>
      <Suspense fallback={<p role="status">Loading knowledge tools…</p>}>
        <KnowledgeAssistant path={path} token={accessToken} />
      </Suspense>
      <h2>AI code reviews</h2>
      <p>
        Demo provider produces deterministic observations. Submitted code is
        never executed.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit.mutate();
        }}
      >
        <label>
          Python source
          <textarea
            required
            maxLength={30000}
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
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
  findings: Finding[];
  version: number;
  status: string;
  error: string | null;
}
function Review({ path, token }: { path: string; token: string }) {
  const cache = useQueryClient();
  const [severity, setSeverity] = useState("");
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
          action === "retry" ? { version: q.data!.version } : undefined,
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
        <button disabled={job.isPending} onClick={() => job.mutate("retry")}>
          Retry review
        </button>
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
      {update.error && <p role="alert">{update.error.message}</p>}
      {q.data.status === "completed" && q.data.findings.length === 0 && (
        <p>
          The demonstration rules found no observations. This limited review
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
