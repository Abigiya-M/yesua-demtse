#!/usr/bin/env python3
"""Embed data/laws/*.json and store vectors (FAISS memory file or pgvector).

Usage:
  python -m app.build_index
  python -m app.build_index --hashing
  python -m app.build_index --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
"""

from __future__ import annotations

import argparse
import logging
import sys

from app.config import load_settings
from app.embeddings import HashingEmbedder, build_embedder
from app.retrieval import LawRetriever, create_index

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger("build_index")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build law vector index")
    parser.add_argument(
        "--hashing",
        action="store_true",
        help="Use deterministic hashing embedder (no model download)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Exact sentence-transformers model name (overrides config)",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Output path for memory index JSON (default data/.faiss/laws_index.json)",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    if args.hashing:
        embedder = HashingEmbedder()
    else:
        embedder = build_embedder(
            settings=settings,
            prefer_hashing=False,
            model_name=args.model,
        )

    index = create_index(settings)
    retriever = LawRetriever(embedder=embedder, index=index, settings=settings)
    retriever.build_index()
    out = retriever.save(None if not args.out else __import__("pathlib").Path(args.out))
    logger.info(
        "index_saved path=%s backend=%s embedder=%s facts=%s",
        out,
        settings.retrieval.vector_backend,
        embedder.model_name,
        len(retriever.facts),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
