"""Embedding backends — multilingual ST by default; hashing fallback for offline/tests."""

from __future__ import annotations

import hashlib
import logging
import re
from abc import ABC, abstractmethod
from typing import Sequence

import numpy as np

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[A-Za-z0-9\u1200-\u137F]+")


class Embedder(ABC):
    @abstractmethod
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        """Return float32 array of shape (n, dim), L2-normalized rows."""

    @property
    @abstractmethod
    def dim(self) -> int: ...

    @property
    def model_name(self) -> str:
        return getattr(self, "_model_name", "unknown")


def _l2_normalize(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.maximum(norms, 1e-12)
    return (mat / norms).astype(np.float32)


class HashingEmbedder(Embedder):
    """Deterministic hashing embedder for local tests / CI (no model download)."""

    def __init__(self, dim: int = 384, model_name: str = "hashing-embedder-v1") -> None:
        self._dim = dim
        self._model_name = model_name

    @property
    def dim(self) -> int:
        return self._dim

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        rows = []
        for text in texts:
            vec = np.zeros(self._dim, dtype=np.float32)
            tokens = _TOKEN_RE.findall((text or "").lower())
            if not tokens:
                tokens = ["_empty_"]
            for tok in tokens:
                digest = hashlib.sha256(tok.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "little") % self._dim
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vec[idx] += sign
            rows.append(vec)
        return _l2_normalize(np.vstack(rows))


class SentenceTransformerEmbedder(Embedder):
    """Hosted/local sentence-transformers model (default BAAI/bge-m3)."""

    def __init__(self, model_name: str | None = None, settings: Settings | None = None) -> None:
        cfg = settings or get_settings()
        self._model_name = model_name or cfg.embeddings.model_name
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "sentence-transformers is not installed. "
                "pip install sentence-transformers  OR use HashingEmbedder / --hashing."
            ) from exc
        logger.info("embedding_model_loading name=%s", self._model_name)
        self._model = SentenceTransformer(self._model_name)
        # Probe dimension
        probe = self._model.encode(["probe"], normalize_embeddings=True)
        self._dim = int(np.asarray(probe).shape[-1])

    @property
    def dim(self) -> int:
        return self._dim

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self._dim), dtype=np.float32)
        vectors = self._model.encode(
            list(texts),
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)


def build_embedder(
    *,
    settings: Settings | None = None,
    prefer_hashing: bool = False,
    model_name: str | None = None,
) -> Embedder:
    cfg = settings or get_settings()
    name = model_name or cfg.embeddings.model_name
    if prefer_hashing or name.startswith("hashing"):
        return HashingEmbedder()
    try:
        return SentenceTransformerEmbedder(model_name=name, settings=cfg)
    except RuntimeError:
        logger.warning("embedding_fallback=hashing reason=sentence_transformers_missing")
        return HashingEmbedder()
