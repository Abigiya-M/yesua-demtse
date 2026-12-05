"""FastAPI application entrypoint (AI pipeline API)."""

from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Query

from app import __version__
from app.config import get_settings
from app.pipeline import Pipeline, handle_message
from app.retrieval import find_services
from app.embeddings import HashingEmbedder
from app.retrieval import LawRetriever
from app.schemas import (
    CaseType,
    HealthResponse,
    MessageRequest,
    MessageResponse,
)

logger = logging.getLogger(__name__)

_pipeline: Pipeline | None = None


def get_pipeline() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        settings = get_settings()
        _pipeline = Pipeline(
            settings=settings,
            prefer_hashing_embeddings=True,
            law_retriever=LawRetriever(
                embedder=HashingEmbedder(),
                settings=settings,
            ),
        )
        _pipeline.laws.build_index()
    return _pipeline


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    settings = get_settings()
    logger.info(
        "starting yesua-demtse-ai version=%s models=%s",
        __version__,
        settings.model_ids(),
    )
    # Warm pipeline (hashing embedder — no network).
    get_pipeline()
    yield


app = FastAPI(
    title="Yesua Demtse AI",
    description="AI integration layer for Her Voice (GBV support). Survivor endpoints need no auth.",
    version=__version__,
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        models=settings.model_ids(),
    )


@app.post("/message", response_model=MessageResponse)
def post_message(body: MessageRequest) -> MessageResponse:
    """Survivor message endpoint — no authentication. Random session_id if omitted."""
    session_id = body.session_id or str(uuid.uuid4())
    payload = handle_message(
        session_id=session_id,
        text=body.text,
        channel=body.channel,
        language_setting=body.language_setting,
        option=body.option,
        region=body.region,
        pipeline=get_pipeline(),
    )
    return MessageResponse.model_validate(payload.model_dump())


@app.get("/rights")
def get_rights(
    case_type: str | None = Query(default=None),
    language: str = Query(default="en"),
    q: str | None = Query(default=None),
) -> dict[str, Any]:
    """Return verified law facts only (placeholders until legal review)."""
    pipe = get_pipeline()
    types: list[CaseType] = []
    if case_type:
        try:
            types = [CaseType(case_type)]
        except ValueError:
            types = []
    query = q or case_type or "rights"
    facts = pipe.laws.retrieve_laws(
        query,
        types,  # empty list → no case-type filter
        k=3,
        min_score=0.01,
    )
    lang = "am" if language == "am" else "en"
    items = []
    for fact in facts:
        items.append(
            {
                "id": fact.id,
                "title": fact.title,
                "text": fact.text_am if lang == "am" else fact.text_en,
                "source": fact.source,
                "version_date": str(fact.version_date),
                "label": (
                    "[VERIFY] ይህ መረጃ ነው እንጂ ሕጋዊ ምክር አይደለም።"
                    if lang == "am"
                    else "This is information, not legal advice."
                ),
            }
        )
    return {"items": items, "count": len(items)}


@app.get("/shelters")
def get_shelters(
    town: str | None = Query(default=None),
    need: str | None = Query(default="shelter"),
) -> dict[str, Any]:
    """Verified shelter entries only — never street addresses."""
    settings = get_settings()
    items = find_services(town=town, type="shelter", need=need, settings=settings)
    # Defense in depth
    for item in items:
        item.pop("address", None)
    return {"items": items, "count": len(items)}
