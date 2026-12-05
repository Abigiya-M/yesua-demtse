"""Privacy: coordinates never appear in logs, events, DB rows, or FakeLLM input."""

from __future__ import annotations

import logging

from app.events import clear_events, get_events
from app.llm import FakeLLMClient
from app.nearby import find_nearby
from app.pipeline import Pipeline, handle_message
from app.playbooks import InMemorySessionStore, PlaybookEngine
from app.embeddings import HashingEmbedder
from app.retrieval import LawRetriever
from app.schemas import (
    CaseType,
    DangerLevel,
    LangLLMOutput,
    LanguageCode,
    ReplyLLMOutput,
    SafetyLLMOutput,
    TriageLLMOutput,
)
from app.telegram_bot import TelegramNearbyBot
from fastapi.testclient import TestClient
from app.main import app


def test_nearby_and_telegram_never_log_coordinates(settings, caplog, monkeypatch):
    clear_events()
    fake = FakeLLMClient(
        {
            "lang": LangLLMOutput(language="en"),
            "triage": TriageLLMOutput(
                language=LanguageCode.EN,
                types=[CaseType.DOMESTIC_VIOLENCE],
                danger_level=DangerLevel.LOW,
                minor_flag=False,
                selfharm_flag=False,
                unsure=False,
            ),
            "reply": ReplyLLMOutput(reply="ok", fact_ids_used=[], needs_human=False),
            "safety": SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"}),
        }
    )
    store = InMemorySessionStore()
    laws = LawRetriever(embedder=HashingEmbedder(), settings=settings)
    laws.build_index()
    pipe = Pipeline(
        llm=fake,
        settings=settings,
        playbook_engine=PlaybookEngine(store=store, settings=settings),
        law_retriever=laws,
        store=store,
    )

    planted_lat, planted_lon = 9.031234, 38.749876

    with caplog.at_level(logging.INFO):
        find_nearby(
            {"lat": planted_lat, "lon": planted_lon},
            need="medical",
            settings=settings,
        )
        bot = TelegramNearbyBot(pipeline=pipe, settings=settings)
        bot.handle_update(
            {
                "update_id": 1,
                "message": {
                    "chat": {"id": 99},
                    "location": {"latitude": planted_lat, "longitude": planted_lon},
                },
            }
        )
        handle_message(
            "priv1",
            "I need help",
            "api",
            "en",
            option="nearby_town:addis_ababa",
            pipeline=pipe,
            settings=settings,
        )
        import app.main as main_mod

        monkeypatch.setattr(main_mod, "_pipeline", pipe)
        client = TestClient(app)
        client.post(
            "/nearby",
            json={
                "need": "medical",
                "location": {"lat": planted_lat, "lon": planted_lon},
                "language": "en",
            },
        )

    llm_blob = "".join(str(x) for x in getattr(fake, "recorded_inputs", []))
    blob = caplog.text + str(get_events()) + llm_blob
    assert str(planted_lat) not in blob
    assert str(planted_lon) not in blob
    assert "9.031234" not in blob
    assert "38.749876" not in blob
    # Session store must not hold coords
    for st in store._data.values():
        assert "9.031234" not in str(st.__dict__)
