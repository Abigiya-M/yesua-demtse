"""Reply writer tests."""

from __future__ import annotations

from app.data_loaders import load_laws
from app.llm import FakeLLMClient, LLMBlockedError
from app.reply import LEGAL_LABEL_EN, append_sources_and_label, write_reply
from app.schemas import PlaybookStep, ReplyLLMOutput


def _step() -> PlaybookStep:
    return PlaybookStep(
        id="listen_and_options",
        text_en="You can learn about your rights.",
        text_am="[VERIFY] ስለ መብቶችዎ መማር ይችላሉ።",
        required_fact_kinds=["law"],
        options=[{"id": "rights", "label_en": "Rights"}],
    )


def test_write_reply_appends_source_and_label(settings):
    laws = load_laws(settings=settings)
    fact = next(f for f in laws if f.id == "VERIFY_LAW_ID_2")
    llm = FakeLLMClient(
        [
            ReplyLLMOutput(
                reply="It is not your fault. You can learn about your rights.",
                fact_ids_used=[fact.id],
                needs_human=False,
            )
        ]
    )
    out = write_reply(
        "en",
        "he hit me last week",
        _step(),
        [fact],
        [{"id": "rights", "label_en": "Rights"}],
        llm=llm,
        settings=settings,
    )
    assert out["fallback_used"] is False
    assert fact.source in out["reply"]
    assert LEGAL_LABEL_EN in out["reply"]
    assert out["fact_ids_used"] == [fact.id]
    assert out["sources"]


def test_write_reply_llm_failure_not_sure(settings):
    out = write_reply(
        "en",
        "hello",
        _step(),
        [],
        [],
        llm=FakeLLMClient([LLMBlockedError("blocked")]),
        settings=settings,
    )
    assert out["needs_human"] is True
    assert out["fallback_used"] is True
    assert "not sure" in out["reply"].lower()


def test_append_sources_only_for_used_facts(settings):
    laws = load_laws(settings=settings)
    text, cites = append_sources_and_label("Hello.", [laws[0]], "en")
    assert "Source:" in text
    assert cites[0].fact_id == laws[0].id
