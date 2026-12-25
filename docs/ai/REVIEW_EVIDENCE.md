# Review evidence validation checkpoint

The existing durable review queue, version fences, cancellation, retry, broker recovery and demo rules remain in place. For the configured external provider, structured findings still pass the bounded Pydantic schema. Before publication, each finding must also quote a nonempty excerpt present in the submitted source. Unsupported evidence is discarded. A line number is retained only when its excerpt appears on that exact line; an unsupported line number is cleared. Duplicate observations with the same category, title and evidence are collapsed. These checks prevent fabricated source text and line claims from appearing as verified findings.

The review page now displays each finding's category and confidence, labels its observed evidence and suggested remediation, and keeps the existing severity filter and finding status controls. The page states that an empty review cannot establish code safety. The code is never executed.

Synthetic provider tests cover invented evidence, unsupported line numbers and duplicates. Focused review tests, Ruff, mypy, frontend unit tests and build pass. This does not prove the model's reasoning is correct: true security impact, multi-file changes, and live provider quality require separate evaluation. Input remains bounded at 30,000 characters; larger changes require a future explicit batching design.
