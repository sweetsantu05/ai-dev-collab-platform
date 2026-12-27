"""Explicit embedding providers. The hash provider is for deterministic testing only."""

import hashlib
import json
import math
import os
import re
import time
from pathlib import PurePosixPath

import httpx
from fastapi import HTTPException
from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, delete, or_, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base
from .intel_models import SourceChunk, uid
from .observability import (
    ai_embedding_job_seconds,
    ai_retrieval_seconds,
    retrieval_scope,
)
from .retrieval import LANGUAGE, SECRET, project_repository_ids, retrieve

DIMENSIONS = 64


class ChunkVector(Base):
    __tablename__ = "chunk_vectors"
    __table_args__ = (
        UniqueConstraint("chunk_id", "provider", "model"),
        Index("ix_vectors_scope", "workspace_id", "provider", "model"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    chunk_id: Mapped[str] = mapped_column(
        ForeignKey("source_chunks.id", ondelete="CASCADE")
    )
    provider: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(100))
    embedding: Mapped[list[float]] = mapped_column(Vector(DIMENSIONS))


def configuration():
    provider = os.getenv("EMBEDDING_PROVIDER", "disabled")
    model = (
        "hash-bag-of-words-v1"
        if provider == "demo"
        else os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    )
    return provider, model


def embed(texts: list[str], allow_external: bool = False) -> list[list[float]]:
    provider, model = configuration()
    if not texts or len(texts) > 100 or any(len(text) > 6000 for text in texts):
        raise HTTPException(422, "Embedding input exceeds bounded batch size")
    if provider == "demo":
        result = []
        for text in texts:
            vector = [0.0] * DIMENSIONS
            for word in re.findall(r"\w{2,64}", text.lower()):
                digest = hashlib.sha256(word.encode()).digest()
                vector[int.from_bytes(digest[:2], "big") % DIMENSIONS] += (
                    1 if digest[2] % 2 else -1
                )
            norm = math.sqrt(sum(value * value for value in vector)) or 1
            result.append([value / norm for value in vector])
        return result
    if provider != "openai":
        raise HTTPException(503, "Embedding provider is disabled")
    if not allow_external:
        raise HTTPException(
            422, "Consent is required for external embedding processing"
        )
    if any(SECRET.search(text) for text in texts):
        raise HTTPException(422, "Likely credentials excluded from external processing")
    key = os.getenv("EMBEDDING_API_KEY")
    if not key:
        raise HTTPException(503, "Embedding credentials are missing")
    try:
        # Bound bytes before JSON decoding so an upstream cannot exhaust API memory.
        with httpx.stream(
            "POST",
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": "Bearer " + key},
            timeout=20,
            json={"model": model, "input": texts, "dimensions": DIMENSIONS},
        ) as response:
            response.raise_for_status()
            payload = bytearray()
            for chunk in response.iter_bytes():
                payload.extend(chunk)
                if len(payload) > 1_000_000:
                    raise ValueError("Embedding response exceeds size limit")
        data = json.loads(payload)["data"]
        if not isinstance(data, list) or any(
            not isinstance(row, dict) or type(row.get("index")) is not int
            for row in data
        ):
            raise ValueError("Invalid embedding response")
        data.sort(key=lambda row: row["index"])
        vectors = [row["embedding"] for row in data]
        if len(vectors) != len(texts) or [row["index"] for row in data] != list(
            range(len(texts))
        ):
            raise ValueError("Incomplete response")
        if any(
            not isinstance(vector, list)
            or len(vector) != DIMENSIONS
            or any(
                type(value) not in (int, float) or not math.isfinite(value)
                for value in vector
            )
            for vector in vectors
        ):
            raise ValueError("Invalid vector")
        return vectors
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, "Embedding provider request failed") from exc


def require_postgres(db: Session):
    if db.get_bind().dialect.name != "postgresql":
        raise HTTPException(503, "Vector operations require PostgreSQL with pgvector")


def embed_repository(
    db: Session, workspace_id: str, repository_id: str, allow_external: bool
):
    started = time.monotonic()
    try:
        return _embed_repository(db, workspace_id, repository_id, allow_external)
    finally:
        ai_embedding_job_seconds.observe(time.monotonic() - started)


def _embed_repository(
    db: Session, workspace_id: str, repository_id: str, allow_external: bool
):
    require_postgres(db)
    chunks = list(
        db.scalars(
            select(SourceChunk)
            .where(
                SourceChunk.workspace_id == workspace_id,
                SourceChunk.repository_id == repository_id,
            )
            .order_by(SourceChunk.path, SourceChunk.first_line)
            .limit(101)
        )
    )
    if not chunks or len(chunks) > 100:
        raise HTTPException(422, "Index between 1 and 100 chunks before embedding")
    provider, model = configuration()
    current_ids = set(
        db.scalars(
            select(ChunkVector.chunk_id).where(
                ChunkVector.workspace_id == workspace_id,
                ChunkVector.chunk_id.in_([chunk.id for chunk in chunks]),
                ChunkVector.provider == provider,
                ChunkVector.model == model,
            )
        )
    )
    missing = [chunk for chunk in chunks if chunk.id not in current_ids]
    vectors = embed([chunk.body for chunk in missing], allow_external) if missing else []
    db.add_all(
        ChunkVector(
            workspace_id=workspace_id,
            chunk_id=chunk.id,
            provider=provider,
            model=model,
            embedding=vector,
        )
        for chunk, vector in zip(missing, vectors, strict=True)
    )
    db.execute(
        delete(ChunkVector).where(
            ChunkVector.workspace_id == workspace_id,
            ChunkVector.chunk_id.in_([chunk.id for chunk in chunks]),
            or_(ChunkVector.provider != provider, ChunkVector.model != model),
        )
    )
    return {
        "chunks": len(chunks),
        "provider": provider,
        "model": model,
        "dimensions": DIMENSIONS,
    }


def vector_search(
    db: Session,
    workspace_id: str,
    query: str,
    allow_external: bool,
    *,
    project_id: str | None = None,
    repository_id: str | None = None,
):
    started = time.monotonic()
    try:
        return _vector_search(
            db, workspace_id, query, allow_external,
            project_id=project_id, repository_id=repository_id,
        )
    finally:
        ai_retrieval_seconds.labels(
            "vector", retrieval_scope(project_id, repository_id)
        ).observe(time.monotonic() - started)


def _vector_search(
    db: Session,
    workspace_id: str,
    query: str,
    allow_external: bool,
    *,
    project_id: str | None = None,
    repository_id: str | None = None,
):
    require_postgres(db)
    provider, model = configuration()
    if project_id is not None and not db.scalar(
        select(project_repository_ids(workspace_id, project_id).exists())
    ):
        return {
            "mode": "deterministic_test_vectors" if provider == "demo" else "semantic",
            "provider": provider,
            "model": model,
            "sources": [],
        }
    vector = embed([query], allow_external)[0]
    distance = ChunkVector.embedding.cosine_distance(vector)
    search = (
        select(SourceChunk, distance)
        .join(ChunkVector, ChunkVector.chunk_id == SourceChunk.id)
        .where(
            SourceChunk.workspace_id == workspace_id,
            ChunkVector.workspace_id == workspace_id,
            ChunkVector.provider == provider,
            ChunkVector.model == model,
        )
        .order_by(distance, SourceChunk.id)
        .limit(5)
    )
    if project_id is not None:
        search = search.where(
            SourceChunk.repository_id.in_(
                project_repository_ids(workspace_id, project_id)
            )
        )
    if repository_id is not None:
        search = search.where(SourceChunk.repository_id == repository_id)
    rows = db.execute(search)
    return {
        "mode": "deterministic_test_vectors" if provider == "demo" else "semantic",
        "provider": provider,
        "model": model,
        "sources": [
            {
                "id": chunk.id,
                "title": chunk.path,
                "text": chunk.body[:1500],
                "first_line": chunk.first_line,
                "last_line": chunk.last_line,
                "commit": chunk.commit_sha,
                "branch": chunk.branch,
                "repository_id": chunk.repository_id,
                "kind": "source",
                "language": LANGUAGE.get(
                    PurePosixPath(chunk.path).suffix.lower(), "text"
                ),
                "similarity": 1 - float(score),
            }
            for chunk, score in rows
            if score is not None and 1 - float(score) >= 0.1
        ],
    }


def hybrid_search(
    db: Session,
    workspace_id: str,
    query: str,
    allow_external: bool,
    *,
    project_id: str | None = None,
    repository_id: str | None = None,
):
    started = time.monotonic()
    try:
        return _hybrid_search(
            db, workspace_id, query, allow_external,
            project_id=project_id, repository_id=repository_id,
        )
    finally:
        ai_retrieval_seconds.labels(
            "hybrid", retrieval_scope(project_id, repository_id)
        ).observe(time.monotonic() - started)


def _hybrid_search(
    db: Session,
    workspace_id: str,
    query: str,
    allow_external: bool,
    *,
    project_id: str | None = None,
    repository_id: str | None = None,
):
    """Merge bounded, identically scoped keyword and vector ranks by source ID."""
    keyword = retrieve(
        db,
        workspace_id,
        query,
        k=10,
        project_id=project_id,
        repository_id=repository_id,
    )
    semantic = vector_search(
        db,
        workspace_id,
        query,
        allow_external,
        project_id=project_id,
        repository_id=repository_id,
    )
    ranked: dict[tuple[str, str], tuple[float, dict]] = {}
    for results in (keyword, semantic["sources"]):
        for position, source in enumerate(results, 1):
            identity = (source.get("kind", "source"), source["id"])
            previous_score, previous_source = ranked.get(identity, (0.0, source))
            ranked[identity] = (
                previous_score + 1 / (60 + position),
                {**previous_source, **source},
            )
    return {
        "mode": "hybrid",
        "provider": semantic["provider"],
        "vector_mode": semantic["mode"],
        "sources": [
            source
            for _, source in sorted(
                ranked.values(), key=lambda item: (-item[0], item[1]["id"])
            )[:5]
        ],
    }
