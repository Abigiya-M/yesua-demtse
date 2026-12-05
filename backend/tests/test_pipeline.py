"""Pipeline and API endpoint tests."""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from app.embeddings import HashingEmbedder
from app.events import clear_events, get_events
from app.llm import FakeLLMClient
from app.main import app, get_pipeline
from app.pipeline import Pipeline, handle_message
from app.playbooks import InMemorySessionStore, PlaybookEngine
from app.retrieval import LawRetriever, find_services
from app.schemas import (
    CaseType,
    DangerLevel,
    LangLLMOutput,
    LanguageCode,
    ReplyLLMOutput,
    SafetyLLMOutput,
    TriageLLMOutput,
)


def _fake(
    *,
    level: DangerLevel = DangerLevel.MEDIUM,
    types: list[CaseType] | None = None,
    minor: bool = False,
    selfharm: bool = False,
    safety_pass: bool = True,
) -> FakeLLMClient:
    return FakeLLMClient(
        {
            "lang": LangLLMOutput(language="en"),
            "triage": TriageLLMOutput(
                language=LanguageCode.EN,
                types=types or [CaseType.DOMESTIC_VIOLENCE],
                danger_level=level,
                minor_flag=minor,
                selfharm_flag=selfharm,
                unsure=False,
            ),
            "reply": ReplyLLMOutput(
                reply="It is not your fault. You can use the buttons below.",
                fact_ids_used=[],
                needs_human=False,
            ),
            "safety": SafetyLLMOutput(
                **{
                    "pass": safety_pass,
                    "failed_items": [] if safety_pass else [1],
                    "note": "ok" if safety_pass else "fail",
                }
            ),
        }
    )


@pytest.fixture
def pipeline(settings):
    clear_events()
    store = InMemorySessionStore()
    engine = PlaybookEngine(store=store, settings=settings)
    laws = LawRetriever(embedder=HashingEmbedder(), settings=settings)
    laws.build_index()
    return Pipeline(
        llm=_fake(),
        settings=settings,
        playbook_engine=engine,
        law_retriever=laws,
        store=store,
    )


def test_high_level_triggers_emergency(pipeline, settings):
    pipe = Pipeline(
        llm=_fake(level=DangerLevel.HIGH),
        settings=settings,
        playbook_engine=pipeline.playbooks,
        law_retriever=pipeline.laws,
        store=pipeline.store,
    )
    out = handle_message(
        "s1",
        "He will kill me and he is outside",
        "api",
        "en",
        pipeline=pipe,
        settings=settings,
    )
    assert out.level == DangerLevel.HIGH
    assert out.needs_human is True
    assert any(o["id"] == "shelter" for o in out.options)
    assert "Emergency" in out.reply or "hotline" in out.reply.lower()
    events = get_events()
    assert any(e["event_kind"] == "emergency" for e in events)


def test_minor_flag_triggers_emergency(settings):
    clear_events()
    store = InMemorySessionStore()
    pipe = Pipeline(
        llm=_fake(
            level=DangerLevel.MEDIUM,
            types=[CaseType.CHILD_MARRIAGE_OR_ABDUCTION],
            minor=True,
        ),
        settings=settings,
        playbook_engine=PlaybookEngine(store=store, settings=settings),
        law_retriever=LawRetriever(embedder=HashingEmbedder(), settings=settings),
        store=store,
    )
    pipe.laws.build_index()
    out = handle_message("s2", "I am 15", "api", "en", pipeline=pipe, settings=settings)
    assert out.needs_human is True
    assert any(e["event_kind"] == "emergency" for e in get_events())


def test_empty_retrieval_legal_gap(settings):
    clear_events()
    store = InMemorySessionStore()
    engine = PlaybookEngine(store=store, settings=settings)
    empty_laws = LawRetriever(facts=[], embedder=HashingEmbedder(), settings=settings)
    empty_laws.build_index()
    pipe = Pipeline(
        llm=_fake(types=[CaseType.DOMESTIC_VIOLENCE], level=DangerLevel.LOW),
        settings=settings,
        playbook_engine=engine,
        law_retriever=empty_laws,
        store=store,
    )
    # Jump to a step that requires law facts.
    state = engine.ensure_session("s3", case_types=[CaseType.DOMESTIC_VIOLENCE])
    pb = engine.get_playbook(state.playbook_id)
    idx = next(i for i, s in enumerate(pb.steps) if "law" in s.required_fact_kinds)
    state.step_index = idx
    store.save(state)

    out = handle_message(
        "s3",
        "what does the law say",
        "api",
        "en",
        pipeline=pipe,
        settings=settings,
    )
    assert out.needs_human is True
    assert "clear" in out.reply.lower() or "provision" in out.reply.lower()
    gap_events = [e for e in get_events() if e["event_kind"] == "legal_gap"]
    assert gap_events
    # No message text in event payload
    dumped = str(gap_events)
    assert "what does the law say" not in dumped


def test_logs_never_contain_message_text(pipeline, settings, caplog):
    planted = "UNIQUE_SECRET_MESSAGE_TEXT_XYZ"
    with caplog.at_level(logging.INFO):
        handle_message(
            "s4",
            planted,
            "api",
            "en",
            pipeline=pipeline,
            settings=settings,
        )
    assert planted not in caplog.text
    for event in get_events():
        assert planted not in str(event)


def test_shelters_endpoint_no_address(settings, monkeypatch):
    # Reset cached pipeline between tests
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    clear_events()
    client = TestClient(app)
    # Force hashing pipeline without live key
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.get("/shelters")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] >= 1
    assert "results" in body
    for item in body["results"]:
        # Web Service shape: shelters must have null address
        if item.get("type") == "shelter":
            assert item.get("address") is None
        assert item.get("phone") or item.get("hours") is not None
        assert "entry_id" in item


def test_message_endpoint_assigns_session(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    # Inject pipeline with fake LLM via get_pipeline override
    store = InMemorySessionStore()
    pipe = Pipeline(
        llm=_fake(level=DangerLevel.LOW, types=[CaseType.NOT_GBV_OR_UNCLEAR]),
        settings=settings,
        playbook_engine=PlaybookEngine(store=store, settings=settings),
        law_retriever=LawRetriever(embedder=HashingEmbedder(), settings=settings),
        store=store,
    )
    pipe.laws.build_index()
    monkeypatch.setattr(main_mod, "_pipeline", pipe)

    client = TestClient(app)
    res = client.post(
        "/message",
        json={"text": "I have a general question about my rights", "language_setting": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["session_id"]
    assert "reply" in data


def test_find_services_no_street_in_views(settings):
    views = find_services(type="shelter", settings=settings)
    assert views
    assert all("address" not in v for v in views)
