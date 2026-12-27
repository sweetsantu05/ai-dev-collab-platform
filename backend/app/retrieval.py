"""Permission checks belong to the caller; every query still requires a workspace."""

import hashlib
import re
import time
from collections import Counter
from pathlib import PurePosixPath

from sqlalchemy import delete, false, func, or_, select
from sqlalchemy.orm import Session

from .intel_models import Knowledge, SourceChunk
from .observability import ai_retrieval_seconds, retrieval_scope
from .work_models import Issue, Sprint

SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-(?:proj-)?|AKIA)[A-Za-z0-9_-]{16,}|(?:password|api[_-]?key|token|secret)\s*[:=]\s*['\"][^'\"\s]{8,}",
    re.IGNORECASE,
)
SKIP = {
    ".git",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "target",
    ".venv",
    "__pycache__",
    "credentials",
    "secrets",
    "coverage",
}
EXT = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".md",
    ".rst",
    ".txt",
    ".go",
    ".rs",
    ".java",
    ".css",
    ".sql",
    ".rb",
}
LANGUAGE = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".sql": "sql",
    ".rb": "ruby",
    ".md": "markdown",
    ".rst": "restructuredtext",
}
STOP = {
    "what",
    "does",
    "that",
    "with",
    "this",
    "have",
    "where",
    "which",
    "from",
    "there",
    "the",
    "how",
    "and",
    "for",
    "are",
    "can",
    "about",
    "please",
    "explain",
}

CODE_BOUNDARY = re.compile(
    r"^\s*(?:async\s+def|def|class|export\s+(?:async\s+)?function|"
    r"(?:async\s+)?function|interface|func|fn|impl|struct)\s+\w"
)


def chunk_lines(path: str, body: str):
    """Keep source line locations while separating nearby functions/headings."""
    markdown = PurePosixPath(path).suffix.lower() in {".md", ".rst"}
    start = 1
    lines: list[str] = []
    length = 0
    in_fence = False
    for number, line in enumerate(body.splitlines(), 1):
        heading = markdown and not in_fence and bool(re.match(r"^#{1,6}\s", line))
        boundary = heading or (not markdown and bool(CODE_BOUNDARY.match(line)))
        if lines and (boundary or len(lines) == 35 or length + len(line) + 1 > 6000):
            if any(part.strip() for part in lines):
                yield start, number - 1, "\n".join(lines)
            lines = []
            length = 0
        if len(line) > 6000:
            continue
        if not lines:
            start = number
        lines.append(line)
        length += len(line) + 1
        if markdown and line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
    if lines and any(part.strip() for part in lines):
        yield start, start + len(lines) - 1, "\n".join(lines)


def remove_snapshot(db: Session, workspace_id: str, repository_id: str):
    db.execute(
        delete(SourceChunk).where(
            SourceChunk.workspace_id == workspace_id,
            SourceChunk.repository_id == repository_id,
        )
    )


def eligible_path(path: str) -> bool:
    """Share the same path boundary before download and before durable indexing."""
    name = PurePosixPath(path)
    parts = {part.lower() for part in name.parts}
    return not (
        len(path) > 500
        or name.is_absolute()
        or ".." in parts
        or "\\" in path
        or any(part.startswith(".") for part in parts)
        or parts & SKIP
        or name.suffix.lower() not in EXT
        or any(
            term in name.stem.lower()
            for term in ("credential", "secret", "private_key")
        )
    )


def index_snapshot(
    db: Session,
    workspace_id: str,
    repository_id: str,
    branch: str,
    commit_sha: str,
    files: dict[str, str],
) -> int:
    """Replace a small, explicitly authorized text snapshot in the caller's transaction."""
    if len(files) > 100 or sum(len(t.encode()) for t in files.values()) > 1024 * 1024:
        raise ValueError("Snapshot exceeds indexing budget")
    if (
        not repository_id
        or len(repository_id) > 200
        or len(branch) > 200
        or len(commit_sha) > 64
    ):
        raise ValueError("Invalid source identifiers")
    remove_snapshot(db, workspace_id, repository_id)
    count = 0
    for path, body in sorted(files.items()):
        if (
            not eligible_path(path)
            or "\x00" in body
            or SECRET.search(body)
            or len(body.encode()) > 64000
        ):
            continue
        for first_line, last_line, chunk in chunk_lines(path, body):
            db.add(
                SourceChunk(
                    workspace_id=workspace_id,
                    repository_id=repository_id,
                    branch=branch,
                    commit_sha=commit_sha,
                    path=path,
                    first_line=first_line,
                    last_line=last_line,
                    content_hash=hashlib.sha256(chunk.encode()).hexdigest(),
                    body=chunk,
                )
            )
            count += 1
    return count


def index_incremental(
    db: Session,
    workspace_id: str,
    repository_id: str,
    branch: str,
    commit_sha: str,
    prior: dict[str, str],
    manifest: dict[str, str],
    renames: dict[str, str],
    files: dict[str, str],
) -> int:
    """Publish a bounded tree delta while retaining unchanged chunk and vector IDs."""
    if (
        len(manifest) > 25
        or len(files) > 25
        or sum(len(body.encode()) for body in files.values()) > 1024 * 1024
        or len(branch) > 200
        or len(commit_sha) > 64
        or any(not eligible_path(path) for path in manifest)
        or any(
            not isinstance(blob_sha, str)
            or not re.fullmatch(r"[a-f0-9]{40,64}", blob_sha)
            for blob_sha in manifest.values()
        )
        or any(path not in manifest for path in files)
        or bool(set(files) & set(renames))
        or any(
            old not in prior
            or new not in manifest
            or old in manifest
            or prior[old] != manifest[new]
            for new, old in renames.items()
        )
    ):
        raise ValueError("Invalid incremental source manifest")
    retained = {
        path: path
        for path, sha in manifest.items()
        if prior.get(path) == sha and path not in files
    }
    retained.update(renames)
    if set(manifest) != set(retained) | set(files):
        raise ValueError("Incomplete incremental source manifest")
    old_to_new = {old: new for new, old in retained.items()}
    if len(old_to_new) != len(retained):
        raise ValueError("Conflicting source renames")
    chunks = list(
        db.scalars(
            select(SourceChunk).where(
                SourceChunk.workspace_id == workspace_id,
                SourceChunk.repository_id == repository_id,
            )
        )
    )
    count = 0
    changed_old: dict[str, list[SourceChunk]] = {path: [] for path in files}
    for chunk in chunks:
        new_path = old_to_new.get(chunk.path)
        if new_path is None:
            if chunk.path in changed_old:
                changed_old[chunk.path].append(chunk)
            else:
                db.delete(chunk)
            continue
        chunk.path = new_path
        chunk.branch = branch
        chunk.commit_sha = commit_sha
        count += 1
    for path, body in sorted(files.items()):
        previous = changed_old[path]
        if "\x00" not in body and not SECRET.search(body) and len(body.encode()) <= 64000:
            for first_line, last_line, content in chunk_lines(path, body):
                content_hash = hashlib.sha256(content.encode()).hexdigest()
                matching = next(
                    (
                        row
                        for row in previous
                        if row.content_hash == content_hash and row.body == content
                    ),
                    None,
                )
                if matching is not None:
                    previous.remove(matching)
                    matching.branch = branch
                    matching.commit_sha = commit_sha
                    matching.first_line = first_line
                    matching.last_line = last_line
                else:
                    db.add(
                        SourceChunk(
                            workspace_id=workspace_id,
                            repository_id=repository_id,
                            branch=branch,
                            commit_sha=commit_sha,
                            path=path,
                            first_line=first_line,
                            last_line=last_line,
                            content_hash=content_hash,
                            body=content,
                        )
                    )
                count += 1
        for stale in previous:
            db.delete(stale)
    return count


def tokens(text: str) -> list[str]:
    return re.findall(r"[\w]{2,64}", text.casefold())


def project_repository_ids(workspace_id: str, project_id: str):
    """Use current, tenant-owned project links for both retrieval strategies."""
    from .github_routes import Connection
    from .work_references import ProjectRepository

    return (
        select(ProjectRepository.repository_id)
        .join(Connection, Connection.id == ProjectRepository.repository_id)
        .where(
            ProjectRepository.project_id == project_id,
            Connection.workspace_id == workspace_id,
        )
    )


def retrieve(
    db: Session,
    workspace_id: str,
    query: str,
    k: int = 5,
    *,
    project_id: str | None = None,
    repository_id: str | None = None,
    document_ids: list[str] | None = None,
) -> list[dict]:
    started = time.monotonic()
    try:
        return _retrieve(
            db,
            workspace_id,
            query,
            k,
            project_id=project_id,
            repository_id=repository_id,
            document_ids=document_ids,
        )
    finally:
        ai_retrieval_seconds.labels(
            "keyword", retrieval_scope(project_id, repository_id, document_ids)
        ).observe(time.monotonic() - started)


def _retrieve(
    db: Session,
    workspace_id: str,
    query: str,
    k: int = 5,
    *,
    project_id: str | None = None,
    repository_id: str | None = None,
    document_ids: list[str] | None = None,
) -> list[dict]:
    terms = list(dict.fromkeys(w for w in tokens(query) if w not in STOP))[:12]
    if not terms:
        return []

    def matches(column):
        return or_(*(func.lower(column).contains(t, autoescape=True) for t in terms))

    docs_query = (
        select(Knowledge)
        .where(
            Knowledge.workspace_id == workspace_id,
            Knowledge.archived.is_(False),
            or_(matches(Knowledge.body), matches(Knowledge.title)),
        )
        .order_by(Knowledge.updated_at.desc(), Knowledge.id)
        .limit(120)
    )
    if project_id is not None:
        docs_query = docs_query.where(Knowledge.project_id == project_id)
    if repository_id is not None:
        docs_query = docs_query.where(false())
    if document_ids:
        docs_query = docs_query.where(Knowledge.id.in_(document_ids))
    chunks_query = (
        select(SourceChunk)
        .where(
            SourceChunk.workspace_id == workspace_id,
            or_(matches(SourceChunk.path), matches(SourceChunk.body)),
        )
        .order_by(SourceChunk.path, SourceChunk.first_line, SourceChunk.id)
        .limit(120)
    )
    if project_id is not None:
        chunks_query = chunks_query.where(
            SourceChunk.repository_id.in_(
                project_repository_ids(workspace_id, project_id)
            )
        )
    if repository_id is not None:
        chunks_query = chunks_query.where(SourceChunk.repository_id == repository_id)
    if document_ids:
        chunks_query = chunks_query.where(false())
    docs = db.scalars(docs_query)
    chunks = db.scalars(chunks_query)
    candidates: list[dict] = []
    if project_id is not None and repository_id is None and not document_ids:
        issues = db.scalars(
            select(Issue)
            .where(
                Issue.project_id == project_id,
                ~Issue.archived,
                or_(
                    matches(Issue.title),
                    matches(Issue.description),
                    matches(Issue.identifier),
                ),
            )
            .order_by(Issue.updated_at.desc(), Issue.id)
            .limit(60)
        )
        sprints = db.scalars(
            select(Sprint)
            .where(
                Sprint.project_id == project_id,
                or_(matches(Sprint.name), matches(Sprint.goal)),
            )
            .order_by(Sprint.start_date.desc(), Sprint.id)
            .limit(60)
        )
        for issue in issues:
            candidates.append(
                {
                    "kind": "issue",
                    "id": issue.id,
                    "title": issue.identifier + " · " + issue.title,
                    "text": issue.description[:6000] or issue.title,
                    "version": issue.version,
                }
            )
        for sprint in sprints:
            candidates.append(
                {
                    "kind": "sprint",
                    "id": sprint.id,
                    "title": sprint.name,
                    "text": sprint.goal[:6000] or sprint.name,
                    "status": sprint.status,
                }
            )
    for doc in docs:
        candidates.append(
            {
                "kind": "knowledge",
                "id": doc.id,
                "title": doc.title,
                "text": doc.body[:6000],
                "version": doc.version,
            }
        )
    for chunk in chunks:
        candidates.append(
            {
                "kind": "source",
                "id": chunk.id,
                "title": chunk.path,
                "text": chunk.body,
                "repository_id": chunk.repository_id,
                "language": LANGUAGE.get(
                    PurePosixPath(chunk.path).suffix.lower(), "text"
                ),
                "branch": chunk.branch,
                "commit": chunk.commit_sha,
                "first_line": chunk.first_line,
                "last_line": chunk.last_line,
            }
        )

    def score(item):
        counts = Counter(tokens(item["text"]))
        return sum(
            min(3, counts[t]) + (3 if t in tokens(item["title"]) else 0) for t in terms
        )

    result = []
    seen = set()
    for item in sorted(candidates, key=score, reverse=True):
        if not score(item) or item["text"] in seen:
            continue
        seen.add(item["text"])
        item["text"] = item["text"][:1500]
        result.append(item)
        if len(result) == k:
            break
    return result
