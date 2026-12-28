import { useState } from "react";
import { request, json } from "./api";

type Analysis = {
  mode: string;
  summary: string;
  citations: { number: number; source_id: string }[];
  sources: { id: string; path: string }[];
  test_suggestions: string[];
  draft_findings: { source_id: string; path: string; title: string; severity: string; evidence: string; remediation: string }[];
  limited_files: boolean;
  disclaimer: string;
};

export function PrAnalysis({ path, accessToken }: { path: string; accessToken: string }) {
  const [allowExternal, setAllowExternal] = useState(false);
  const [result, setResult] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const analyze = async () => {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await request<Analysis>(path + "/analysis", json("POST", { allow_external: allowExternal }), accessToken));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "PR analysis unavailable");
    } finally {
      setBusy(false);
    }
  };
  return <section aria-label="Pull request analysis" className="panel slim">
    <h4>Draft PR intelligence</h4>
    <p>Analyze only the bounded changed-file excerpts shown here. Review the full pull request before acting.</p>
    <label><input type="checkbox" checked={allowExternal} onChange={event => setAllowExternal(event.target.checked)} /> Allow sending selected PR changes to the configured external AI provider</label>
    <button type="button" disabled={busy} onClick={analyze}>{busy ? "Analyzing…" : "Draft PR analysis"}</button>
    {error && <p role="alert">{error}</p>}
    {result && <div aria-live="polite">
      <p><strong>{result.mode === "demo" ? "Deterministic demo analysis" : "External AI draft"}</strong></p>
      <p style={{ whiteSpace: "pre-wrap" }}>{result.summary}</p>
      <h5>Referenced changes</h5>
      <ul>{result.citations.map(citation => <li key={citation.number}>[{citation.number}] {result.sources.find(source => source.id === citation.source_id)?.path ?? "Unavailable source"}</li>)}</ul>
      <h5>Test ideas</h5>
      <ul>{result.test_suggestions.map(suggestion => <li key={suggestion}>{suggestion}</li>)}</ul>
      {result.draft_findings.length > 0 && <><h5>Draft review findings</h5><ul>{result.draft_findings.map((finding, index) => <li key={finding.source_id + index}><strong>{finding.title}</strong> · {finding.severity} · {finding.path}<p>{finding.evidence}</p><p>{finding.remediation}</p></li>)}</ul></>}
      {result.limited_files && <p>Only a limited subset of changed files was reviewed.</p>}
      <p>{result.disclaimer}</p>
    </div>}
  </section>;
}
