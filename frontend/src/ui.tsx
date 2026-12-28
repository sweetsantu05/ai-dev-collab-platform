import { useState, type FormEvent, type ReactNode } from "react";
import { AlertCircle } from "lucide-react";
import { serviceErrorMessage } from "./serviceErrors";
export function Mark() {
  return (
    <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <path
        d="M16 3 28 10v12L16 29 4 22V10L16 3Z"
        stroke="currentColor"
        strokeWidth="1.6"
      />
      <path
        d="m10 12 6-3 6 3-6 4-6-4Zm0 8 6 3 6-3M10 12v8m12-8v8m-6-4v7"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  );
}
export function Brand() {
  return (
    <span className="brand">
      <span className="brandmark">
        <Mark />
      </span>
      <span className="brand-word">
        DevCollab <small>AI</small>
      </span>
    </span>
  );
}
export function Loading() {
  return (
    <div className="loading" role="status">
      <span className="brandmark">
        <Mark />
      </span>{" "}
      Loading…
    </div>
  );
}
export function WorkspacePending({ message }: { message: string }) {
  return (
    <div className="workspace-pending">
      <h1>Opening your workspace</h1>
      <p role="status">{message}</p>
      <div className="workspace-pending-body" aria-hidden="true">
        <span className="workspace-pending-title" />
        <div className="workspace-pending-grid">
          <span />
          <span />
        </div>
        <span className="workspace-pending-panel" />
      </div>
    </div>
  );
}
export function ErrorNotice({
  error,
  retry,
}: {
  error: unknown;
  retry?: () => void;
}) {
  return (
    <div className="notice" role="alert">
      <AlertCircle size={16} />
      {serviceErrorMessage(error)}
      {retry && (
        <button type="button" onClick={retry}>
          Retry
        </button>
      )}
    </div>
  );
}
export function Form({
  onSave,
  children,
  submit,
  className = "",
  reset = true,
  successMessage = "Saved.",
}: {
  onSave: (data: FormData) => Promise<void>;
  children: ReactNode;
  submit: string;
  className?: string;
  reset?: boolean;
  successMessage?: string;
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>(null),
    [success, setSuccess] = useState(false);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    setBusy(true);
    setError(null);
    setSuccess(false);
    try {
      await onSave(new FormData(form));
      if (reset) form.reset();
      setSuccess(true);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form
      className={className}
      onSubmit={save}
      onChange={() => setSuccess(false)}
    >
      <fieldset disabled={busy}>
        {children}
        <button className="primary" type="submit">
          {busy ? "Saving…" : submit}
        </button>
      </fieldset>
      {error != null && <ErrorNotice error={error} />}{" "}
      {success && <small role="status">{successMessage}</small>}
    </form>
  );
}
export function field(data: FormData, name: string) {
  return String(data.get(name) ?? "").trim();
}
export function Heading({
  section,
  title,
  children,
}: {
  section: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <header className="page-head">
      <div>
        <small className="eyebrow">{section}</small>
        <h1>{title}</h1>
      </div>
      {children}
    </header>
  );
}
