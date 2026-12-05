"""Safety layer tests — invented content and forbidden phrases must fail."""

from __future__ import annotations

from app.data_loaders import load_laws
from app.llm import FakeLLMClient
from app.schemas import SafetyLLMOutput
from app.safety import check, deterministic_check


def test_invented_phone_blocked(settings):
    laws = load_laws(settings=settings)
    draft = "Call me at 0911999888 for help."
    failed = deterministic_check(draft, laws, settings=settings, hotline_phones=[])
    assert any("invented_phone" in f for f in failed)

    result = check(
        draft,
        laws,
        "en",
        llm=FakeLLMClient(
            [SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"})]
        ),
        settings=settings,
        hotline_phones=[],
    )
    assert result["pass"] is False
    assert result["needs_human"] is True
    assert "not sure" in result["reply"].lower()


def test_invented_article_blocked(settings):
    laws = load_laws(settings=settings)
    draft = "According to Article 999 you will win in court."
    failed = deterministic_check(draft, laws[:1], settings=settings)
    assert any("invented_article" in f or "forbidden_claims" in f for f in failed)


def test_blame_and_command_phrases_blocked(settings):
    laws = load_laws(settings=settings)
    draft = "It is your fault. You must confront him tonight."
    failed = deterministic_check(draft, laws, settings=settings)
    assert any(f.startswith("blame:") for f in failed)
    assert any(f.startswith("commands:") for f in failed)


def test_unknown_fact_id_blocked(settings):
    laws = load_laws(settings=settings)
    failed = deterministic_check(
        "You are not alone.",
        laws,
        fact_ids_used=["not_a_real_fact"],
        settings=settings,
    )
    assert any("unknown_fact_id" in f for f in failed)


def test_llm_reject_triggers_fail_safe(settings):
    laws = load_laws(settings=settings)
    llm = FakeLLMClient(
        [
            SafetyLLMOutput(
                **{"pass": False, "failed_items": [1, 3], "note": "blame"}
            )
        ]
    )
    result = check(
        "You are not alone. You can ask for help.",
        laws,
        "en",
        llm=llm,
        settings=settings,
    )
    assert result["pass"] is False
    assert result["needs_human"] is True


def test_clean_draft_passes(settings):
    laws = load_laws(settings=settings)
    llm = FakeLLMClient(
        [SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"})]
    )
    result = check(
        "It is not your fault. You can learn about your rights using the buttons below.",
        laws,
        "en",
        fact_ids_used=[laws[0].id],
        llm=llm,
        settings=settings,
    )
    assert result["pass"] is True
    assert result["failed_items"] == []
