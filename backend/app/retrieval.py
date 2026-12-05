"""Law / service retrieval — vector search for laws; structured filter for services.

FAISS in-memory and pgvector backends share VectorIndex. Never return shelter
street addresses.
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from app.config import Settings, get_settings
from app.data_loaders import load_laws, load_services, public_service_view, verified_services
from app.embeddings import Embedder, HashingEmbedder, build_embedder
from app.schemas import CaseType, Fact, ServiceEntry

logger = logging.getLogger(__name__)


class VectorIndex(ABC):
    @abstractmethod
    def build(self, ids: Sequence[str], vectors: np.ndarray) -> None: ...

    @abstractmethod
    def search(self, query: np.ndarray, k: int) -> list[tuple[str, float]]:
        """Return (id, score) pairs, highest score first. Score is cosine similarity."""

    @abstractmethod
    def save(self, path: Path) -> None: ...

    @classmethod
    @abstractmethod
    def load(cls, path: Path) -> "VectorIndex": ...


class FaissMemoryIndex(VectorIndex):
    """In-memory FAISS flat IP index over L2-normalized vectors (= cosine)."""

    def __init__(self) -> None:
        self._ids: list[str] = []
        self._vectors: np.ndarray | None = None
        self._index: Any | None = None

    def build(self, ids: Sequence[str], vectors: np.ndarray) -> None:
        if len(ids) != len(vectors):
            raise ValueError("ids and vectors length mismatch")
        self._ids = list(ids)
        mat = np.asarray(vectors, dtype=np.float32)
        if mat.ndim != 2:
            raise ValueError("vectors must be 2-D")
        try:
            import faiss  # type: ignore
        except ImportError:
            # Pure numpy fallback when faiss is not installed.
            self._index = None
            self._vectors = mat
            logger.warning("faiss_missing using_numpy_fallback")
            return
        index = faiss.IndexFlatIP(mat.shape[1])
        index.add(mat)
        self._index = index
        self._vectors = mat

    def search(self, query: np.ndarray, k: int) -> list[tuple[str, float]]:
        if not self._ids or self._vectors is None:
            return []
        q = np.asarray(query, dtype=np.float32)
        if q.ndim == 1:
            q = q.reshape(1, -1)
        k = min(k, len(self._ids))
        if self._index is not None:
            scores, indices = self._index.search(q, k)
            out: list[tuple[str, float]] = []
            for score, idx in zip(scores[0], indices[0], strict=False):
                if idx < 0:
                    continue
                out.append((self._ids[int(idx)], float(score)))
            return out
        # numpy cosine (vectors assumed normalized)
        sims = (self._vectors @ q.T).reshape(-1)
        order = np.argsort(-sims)[:k]
        return [(self._ids[int(i)], float(sims[int(i)])) for i in order]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ids": self._ids,
            "vectors": self._vectors.tolist() if self._vectors is not None else [],
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
        # Optional binary faiss sidecar
        if self._index is not None:
            try:
                import faiss  # type: ignore

                faiss.write_index(self._index, str(path.with_suffix(".faiss")))
            except Exception:  # noqa: BLE001
                logger.warning("faiss_save_skipped")

    @classmethod
    def load(cls, path: Path) -> "FaissMemoryIndex":
        obj = cls()
        payload = json.loads(path.read_text(encoding="utf-8"))
        ids = list(payload.get("ids") or [])
        vectors = np.asarray(payload.get("vectors") or [], dtype=np.float32)
        if len(ids) and vectors.size:
            obj.build(ids, vectors)
        return obj


class PgvectorIndex(VectorIndex):
    """PostgreSQL + pgvector backend behind the same interface."""

    def __init__(self, dsn: str, table: str = "law_embeddings") -> None:
        self.dsn = dsn
        self.table = table
        self._dim: int | None = None

    def _connect(self):
        try:
            import psycopg
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("psycopg is required for pgvector backend") from exc
        return psycopg.connect(self.dsn)

    def build(self, ids: Sequence[str], vectors: np.ndarray) -> None:
        mat = np.asarray(vectors, dtype=np.float32)
        if not len(ids):
            return
        self._dim = int(mat.shape[1])
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
                cur.execute(f"DROP TABLE IF EXISTS {self.table}")
                cur.execute(
                    f"""
                    CREATE TABLE {self.table} (
                        id TEXT PRIMARY KEY,
                        embedding vector({self._dim})
                    )
                    """
                )
                for fact_id, vec in zip(ids, mat, strict=True):
                    cur.execute(
                        f"INSERT INTO {self.table} (id, embedding) VALUES (%s, %s)",
                        (fact_id, vec.tolist()),
                    )
            conn.commit()
        logger.info("pgvector_index_built rows=%s dim=%s", len(ids), self._dim)

    def search(self, query: np.ndarray, k: int) -> list[tuple[str, float]]:
        q = np.asarray(query, dtype=np.float32).reshape(-1)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    SELECT id, 1 - (embedding <=> %s::vector) AS score
                    FROM {self.table}
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s
                    """,
                    (q.tolist(), q.tolist(), k),
                )
                rows = cur.fetchall()
        return [(str(r[0]), float(r[1])) for r in rows]

    def save(self, path: Path) -> None:
        # Data already persisted in Postgres; write a small pointer file.
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"backend": "pgvector", "table": self.table, "dsn_env": "DATABASE_URL"}),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: Path) -> "PgvectorIndex":
        meta = json.loads(path.read_text(encoding="utf-8"))
        from app.config import get_settings

        dsn = get_settings().database_url
        if not dsn:
            raise RuntimeError("DATABASE_URL required to load pgvector index")
        return cls(dsn=dsn, table=str(meta.get("table") or "law_embeddings"))


def fact_embedding_text(fact: Fact) -> str:
    return f"{fact.title}\n{fact.text_en}\n{fact.text_am}"


def create_index(settings: Settings | None = None) -> VectorIndex:
    cfg = settings or get_settings()
    backend = (cfg.retrieval.vector_backend or "memory").lower()
    if backend == "pgvector":
        if not cfg.database_url:
            raise RuntimeError("DATABASE_URL required for pgvector backend")
        return PgvectorIndex(dsn=cfg.database_url)
    return FaissMemoryIndex()


class LawRetriever:
    def __init__(
        self,
        *,
        facts: list[Fact] | None = None,
        embedder: Embedder | None = None,
        index: VectorIndex | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.facts = facts if facts is not None else load_laws(settings=self.settings)
        self.facts_by_id = {f.id: f for f in self.facts}
        self.embedder = embedder or build_embedder(settings=self.settings, prefer_hashing=True)
        self.index = index or FaissMemoryIndex()
        self._built = False

    def build_index(self) -> None:
        if not self.facts:
            self.index.build([], np.zeros((0, self.embedder.dim), dtype=np.float32))
            self._built = True
            return
        texts = [fact_embedding_text(f) for f in self.facts]
        vectors = self.embedder.embed(texts)
        ids = [f.id for f in self.facts]
        self.index.build(ids, vectors)
        self._built = True
        logger.info(
            "law_index_built count=%s embedder=%s",
            len(ids),
            self.embedder.model_name,
        )

    def save(self, path: Path | None = None) -> Path:
        if not self._built:
            self.build_index()
        out = path or self.settings.resolve_path("data/.faiss/laws_index.json")
        self.index.save(out)
        meta = {
            "embedder": self.embedder.model_name,
            "dim": self.embedder.dim,
            "fact_ids": [f.id for f in self.facts],
        }
        out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return out

    def load(self, path: Path | None = None) -> None:
        src = path or self.settings.resolve_path("data/.faiss/laws_index.json")
        backend = (self.settings.retrieval.vector_backend or "memory").lower()
        if backend == "pgvector":
            self.index = PgvectorIndex.load(src)
        else:
            self.index = FaissMemoryIndex.load(src)
        self._built = True

    def retrieve_laws(
        self,
        clean_text: str,
        case_types: Sequence[CaseType | str],
        k: int | None = None,
        min_score: float | None = None,
    ) -> list[Fact]:
        """Embed message, filter by case_types, vector search, keep score >= min_score.

        Returns [] if none pass (caller must fail-safe / legal-gap path).
        """
        if not self._built:
            self.build_index()

        top_k = k if k is not None else self.settings.embeddings.top_k
        threshold = (
            min_score if min_score is not None else self.settings.embeddings.min_score
        )
        wanted = {
            t.value if isinstance(t, CaseType) else str(t) for t in case_types
        }

        # Restrict candidate set by case type before / after search.
        allowed_ids = {
            f.id
            for f in self.facts
            if not wanted
            or not f.case_types
            or {ct.value for ct in f.case_types} & wanted
        }
        if not allowed_ids:
            return []

        query_vec = self.embedder.embed([clean_text])[0]
        # Over-fetch then filter
        hits = self.index.search(query_vec, k=max(top_k * 5, top_k))
        results: list[Fact] = []
        for fact_id, score in hits:
            if fact_id not in allowed_ids:
                continue
            if score < threshold:
                continue
            fact = self.facts_by_id.get(fact_id)
            if fact is None:
                continue
            results.append(fact)
            if len(results) >= top_k:
                break

        logger.info(
            "retrieve_laws hits=%s threshold=%.3f case_types=%s",
            len(results),
            threshold,
            ",".join(sorted(wanted)) or "-",
        )
        return results


def retrieve_laws(
    clean_text: str,
    case_types: Sequence[CaseType | str],
    k: int = 3,
    min_score: float | None = None,
    *,
    retriever: LawRetriever | None = None,
    settings: Settings | None = None,
) -> list[Fact]:
    engine = retriever or LawRetriever(settings=settings, embedder=HashingEmbedder())
    return engine.retrieve_laws(clean_text, case_types, k=k, min_score=min_score)


def find_services(
    town: str | None = None,
    type: str | None = None,
    need: str | None = None,
    *,
    services: list[ServiceEntry] | None = None,
    settings: Settings | None = None,
) -> list[dict[str, Any]]:
    """Structured filter — verified entries only; never returns street addresses."""
    pool = verified_services(services, settings=settings)
    out: list[ServiceEntry] = []
    for entry in pool:
        if type and entry.kind.value.lower() != type.lower():
            continue
        if town and (entry.town or "").lower().find(town.lower()) < 0:
            continue
        if need:
            need_l = need.lower()
            tags = [n.lower() for n in entry.needs] + [
                c.lower() for c in entry.capabilities
            ]
            if need_l not in tags:
                continue
        out.append(entry)
    return [public_service_view(e) for e in out]
