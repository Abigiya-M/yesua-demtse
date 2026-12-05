"""Pipeline find_help option and emergency-first nearby gating."""

from __future__ import annotations

from app.embeddings import HashingEmbedder
from app.events import clear_events
from app.llm import FakeLLMClient
from app.pipeline import Pipeline, handle_message
from app.playbooks import InMemorySessionStore, PlaybookEngine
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


def _fake(level: DangerLevel = DangerLevel.MEDIUM) -> FakeLLMClient:
    return FakeLLMClient(
        {
            "lang": LangLLMOutput(language="en"),
            "triage": TriageLLMOutput(
                language=LanguageCode.EN,
                types=[CaseType.DOMESTIC_VIOLENCE],
                danger_level=level,
                minor_flag=False,
                selfharm_flag=False,
                unsure=False,
            ),
            "reply": ReplyLLMOutput(
                reply="Support reply.", fact_ids_used=[], needs_human=False
            ),
            "safety": SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"}),
        }
    )


def _pipe(settings, level=DangerLevel.MEDIUM):
    store = InMemorySessionStore()
    laws = LawRetriever(embedder=HashingEmbedder(), settings=settings)
    laws.build_index()
    return Pipeline(
        llm=_fake(level),
        settings=settings,
        playbook_engine=PlaybookEngine(store=store, settings=settings),
        law_retriever=laws,
        store=store,
    )


def test_normal_options_include_find_help(settings):
    clear_events()
    pipe = _pipe(settings, DangerLevel.LOW)
    # Force non-violence unclear so we still get playbook options with find_help injected
    pipe.llm = FakeLLMClient(
        {
            "lang": LangLLMOutput(language="en"),
            "triage": TriageLLMOutput(
                language=LanguageCode.EN,
                types=[CaseType.NOT_GBV_OR_UNCLEAR],
                danger_level=DangerLevel.LOW,
                minor_flag=False,
                selfharm_flag=False,
                unsure=False,
            ),
            "reply": ReplyLLMOutput(reply="ok", fact_ids_used=[], needs_human=False),
            "safety": SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"}),
        }
    )
    out = handle_message("fh1", "hello", "api", "en", pipeline=pipe, settings=settings)
    assert any(o["id"] == "find_help" for o in out.options)


def test_high_danger_find_help_shows_hotlines_first(settings):
    clear_events()
    pipe = _pipe(settings, DangerLevel.HIGH)
    # First message triggers emergency
    handle_message(
        "fh2",
        "he will kill me",
        "api",
        "en",
        pipeline=pipe,
        settings=settings,
    )
    # Then she taps find_help — nearby withheld
    out = handle_message(
        "fh2",
        "ok",
        "api",
        "en",
        option="find_help",
        pipeline=pipe,
        settings=settings,
    )
    assert "Emergency" in out.reply or "hotline" in out.reply.lower() or "000" in out.reply
    assert any(o["id"] == "show_nearby" for o in out.options)
    assert not any(o["id"].startswith("nearby_town:") for o in out.options)


def test_show_nearby_then_town_returns_results(settings):
    clear_events()
    pipe = _pipe(settings, DangerLevel.HIGH)
    handle_message("fh3", "danger", "api", "en", pipeline=pipe, settings=settings)
    unlocked = handle_message(
        "fh3", "x", "api", "en", option="show_nearby", pipeline=pipe, settings=settings
    )
    assert any(o["id"].startswith("nearby_town:") for o in unlocked.options)
    results = handle_message(
        "fh3",
        "x",
        "api",
        "en",
        option="nearby_town:addis_ababa",
        pipeline=pipe,
        settings=settings,
    )
    assert "last verified" in results.reply.lower() or "VERIFY" in results.reply
