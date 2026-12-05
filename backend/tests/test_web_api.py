"""Web client contract tests for survivor and nearby endpoints."""

from __future__ import annotations

import logging

from fastapi.testclient import TestClient

from app.events import clear_events
from app.llm import FakeLLMClient
from app.main import app
from app.pipeline import Pipeline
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


def _fake(**kwargs) -> FakeLLMClient:
    level = kwargs.get("level", DangerLevel.LOW)
    types = kwargs.get("types", [CaseType.NOT_GBV_OR_UNCLEAR])
    return FakeLLMClient(
        {
            "triage": TriageLLMOutput(
                language=LanguageCode.EN,
                types=types,
                danger_level=level,
                minor_flag=False,
                selfharm_flag=False,
                unsure=False,
            ),
            "lang": LangLLMOutput(language="en"),
            "reply": ReplyLLMOutput(reply="You are not alone.", fact_ids_used=[], needs_human=False),
            "safety": SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"}),
        }
    )


def test_shelters_web_shape(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    client = TestClient(app)
    res = client.get("/shelters?language=en")
    assert res.status_code == 200
    body = res.json()
    assert "results" in body
    assert body["count"] >= 1
    for item in body["results"]:
        assert set(item) >= {
            "entry_id",
            "name",
            "type",
            "town",
            "address",
            "phone",
            "hours",
            "serves",
            "status",
            "verified_by",
            "last_verified",
        }
        if item["type"] == "shelter":
            assert item["address"] is None


def test_nearby_post_body_ok_query_rejected(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    client = TestClient(app)
    res = client.post(
        "/nearby",
        json={"need": "medical", "town_id": "addis_ababa", "language": "en"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert "notes" in data
    # GET with coords must not be a valid nearby route
    res_get = client.get("/nearby?lat=9.03&lon=38.74")
    assert res_get.status_code in {404, 405}


def test_nearby_returns_towns_when_no_area(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    client = TestClient(app)
    res = client.post("/nearby", json={"need": "any"})
    assert res.status_code == 200
    assert res.json()["towns"]


def test_message_web_shape(settings, monkeypatch):
    import app.main as main_mod

    store = InMemorySessionStore()
    pipe = Pipeline(
        llm=_fake(),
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
        json={
            "text": "I have a general question",
            "channel": "web",
            "language": "en",
            "delete_after_hours": 24,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "session_id" in data
    assert "escalate" in data
    assert isinstance(data["options"], list)
    assert all(isinstance(o, str) for o in data["options"])


def test_rights_web_shape(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    client = TestClient(app)
    res = client.get("/rights?language=en&case_type=domestic_violence&text=my+rights")
    assert res.status_code == 200
    data = res.json()
    assert "found" in data
    assert "sources" in data
    assert "rights" in data


def test_referral_failure(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    clear_events()
    client = TestClient(app)
    res = client.post(
        "/referral-failure",
        json={
            "region": "addis_ababa",
            "service_type": "shelter",
            "reason": "full",
            "language": "en",
            "entry_id": "shelter_addis_verify_1",
        },
    )
    assert res.status_code == 200
    assert "next" in res.json()


def test_session_delete(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    client = TestClient(app)
    res = client.post("/session/delete", json={"session_id": "abc"})
    assert res.status_code == 200
    assert res.json()["ours_only"] is True


def test_towns_endpoint(settings, monkeypatch):
    import app.main as main_mod

    monkeypatch.setattr(main_mod, "_pipeline", None)
    client = TestClient(app)
    res = client.get("/towns")
    assert res.status_code == 200
    ids = {t["id"] for t in res.json()["towns"]}
    assert "addis_ababa" in ids
    assert "adama" in ids
