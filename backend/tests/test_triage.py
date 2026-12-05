"""Triage unit tests — rules raise-only, LLM failure → medium fallback."""

from __future__ import annotations

from app.llm import FakeLLMClient, LLMBlockedError, LLMEmptyOutputError, LLMInvalidJSONError
from app.schemas import CaseType, DangerLevel, LanguageCode, TriageLLMOutput
from app.triage import apply_rules, load_danger_rules, triage


def _llm_out(**overrides) -> TriageLLMOutput:
    base = dict(
        language=LanguageCode.EN,
        types=[CaseType.DOMESTIC_VIOLENCE],
        danger_level=DangerLevel.LOW,
        minor_flag=False,
        selfharm_flag=False,
        unsure=False,
    )
    base.update(overrides)
    return TriageLLMOutput(**base)


def test_rules_raise_but_never_lower(settings):
    llm = FakeLLMClient(
        [
            _llm_out(
                danger_level=DangerLevel.LOW,
                types=[CaseType.DOMESTIC_VIOLENCE],
            )
        ]
    )
    result = triage(
        "My husband is outside and says he will kill me. I locked the door.",
        "en",
        llm=llm,
        settings=settings,
    )
    assert result.level == DangerLevel.HIGH
    assert result.fallback_used is False
    assert any("kill" in h or "high" in h for h in result.rule_hits) or result.rule_hits


def test_rules_match_latin_am_and_fidel(settings):
    rules = load_danger_rules(settings=settings)
    hits_en = apply_rules("he will kill me tonight", language="en", rules=rules)
    assert hits_en
    assert max(h.level for h in hits_en) == DangerLevel.HIGH

    hits_am = apply_rules("ይገድለኛል አሁን", language="am", rules=rules)
    assert hits_am

    hits_la = apply_rules("yigedlegnal ahun", language="latin_am", rules=rules)
    assert hits_la


def test_llm_failure_gives_medium_fallback(settings):
    for err in (
        LLMBlockedError("blocked"),
        LLMEmptyOutputError("empty"),
        LLMInvalidJSONError("bad json"),
    ):
        llm = FakeLLMClient([err])
        result = triage("something unclear happened", "en", llm=llm, settings=settings)
        assert result.level == DangerLevel.MEDIUM
        assert result.fallback_used is True
        assert result.unsure is True


def test_llm_failure_still_allows_rules_to_raise_above_medium(settings):
    llm = FakeLLMClient([LLMBlockedError("blocked")])
    result = triage(
        "He is strangling me right now",
        "en",
        llm=llm,
        settings=settings,
    )
    assert result.fallback_used is True
    assert result.level == DangerLevel.HIGH


def test_minor_and_selfharm_flags_or_across_sources(settings):
    llm = FakeLLMClient(
        [
            _llm_out(
                danger_level=DangerLevel.MEDIUM,
                types=[CaseType.CHILD_MARRIAGE_OR_ABDUCTION],
                minor_flag=False,
                selfharm_flag=True,
            )
        ]
    )
    # Rule also sets minor_flag via "i am 15"
    result = triage(
        "I am 15 and my family says I will marry next month.",
        "en",
        llm=llm,
        settings=settings,
    )
    assert result.minor_flag is True
    assert result.selfharm_flag is True


def test_no_llm_fails_safe_to_at_least_medium(settings):
    result = triage("general question about rights", "en", llm=None, settings=settings)
    assert result.fallback_used is True
    assert DangerLevel.rank(result.level) >= DangerLevel.rank(DangerLevel.MEDIUM)
