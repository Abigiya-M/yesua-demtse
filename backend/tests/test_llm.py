"""LLM client unit tests (offline Fake + mocked Gemini)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.llm import (
    FakeLLMClient,
    GeminiLLMClient,
    LLMBlockedError,
    LLMEmptyOutputError,
    LLMInvalidJSONError,
    LLMTimeoutError,
)
from app.schemas import CallType, DangerLevel, LanguageCode, TriageLLMOutput, CaseType


def _triage(**overrides) -> TriageLLMOutput:
    base = dict(
        language=LanguageCode.EN,
        types=[CaseType.SEXTORTION],
        danger_level=DangerLevel.MEDIUM,
        minor_flag=False,
        selfharm_flag=False,
        unsure=False,
    )
    base.update(overrides)
    return TriageLLMOutput(**base)


def test_fake_returns_structured_and_records_prompt(fake_llm):
    result = fake_llm.generate_structured(
        call_type=CallType.TRIAGE,
        prompt="cleaned message without pii",
        schema=TriageLLMOutput,
        model_id="test-triage-exact-id",
        temperature=0.0,
        thinking_level="low",
    )
    assert result.danger_level == DangerLevel.MEDIUM
    assert fake_llm.recorded_inputs[0]["prompt"] == "cleaned message without pii"
    assert fake_llm.recorded_inputs[0]["call_type"] == "triage"
    assert fake_llm.metrics[0].model_id == "test-triage-exact-id"
    assert fake_llm.metrics[0].error_type is None


def test_fake_privacy_recording_surfaces_planted_pii():
    """Privacy tests later assert planted names/numbers never appear; Fake must record raw prompts."""
    client = FakeLLMClient([_triage()])
    planted = "my name is Almaz and call 0911223344"
    client.generate_structured(
        call_type="triage",
        prompt=planted,
        schema=TriageLLMOutput,
    )
    assert planted in client.all_recorded_prompts()[0]


def test_fake_empty_raises_typed_error():
    client = FakeLLMClient([])
    with pytest.raises(LLMEmptyOutputError) as exc:
        client.generate_structured(
            call_type=CallType.TRIAGE,
            prompt="hi",
            schema=TriageLLMOutput,
        )
    assert exc.value.error_type == "empty_output"
    assert client.metrics[0].error_type == "empty_output"


def test_fake_invalid_json_raises():
    client = FakeLLMClient(['{"danger_level": "nope"}'])
    with pytest.raises(LLMInvalidJSONError):
        client.generate_structured(
            call_type=CallType.TRIAGE,
            prompt="hi",
            schema=TriageLLMOutput,
        )


def test_fake_propagates_queued_llm_error():
    client = FakeLLMClient([LLMTimeoutError("deadline")])
    with pytest.raises(LLMTimeoutError):
        client.generate_structured(
            call_type=CallType.TRIAGE,
            prompt="hi",
            schema=TriageLLMOutput,
        )


class _FakeInteractions:
    def __init__(self, create_fn):
        self.create = create_fn


class _FakeGenaiClient:
    def __init__(self, create_fn):
        self.interactions = _FakeInteractions(create_fn)


def test_gemini_structured_success(settings):
    payload = _triage().model_dump_json()

    def create(**kwargs):
        assert kwargs["store"] is False
        assert kwargs["model"] == "test-triage-exact-id"
        assert kwargs["generation_config"]["temperature"] == 0.0
        assert kwargs["generation_config"]["thinking_level"] == "minimal"
        assert kwargs["response_format"]["mime_type"] == "application/json"
        assert "schema" in kwargs["response_format"]
        return SimpleNamespace(
            output_text=payload,
            status="completed",
            finish_reason="stop",
            usage=SimpleNamespace(input_tokens=10, output_tokens=20),
            steps=[],
        )

    gem = GeminiLLMClient(settings=settings, client=_FakeGenaiClient(create))
    out = gem.generate_structured(
        call_type=CallType.TRIAGE,
        prompt="synthetic cleaned text",
        schema=TriageLLMOutput,
    )
    assert out.types == [CaseType.SEXTORTION]
    assert gem.metrics[0].input_tokens == 10
    assert gem.metrics[0].output_tokens == 20


def test_gemini_empty_output(settings):
    def create(**_kwargs):
        return SimpleNamespace(
            output_text="   ",
            status="completed",
            finish_reason="stop",
            usage=None,
            steps=[],
        )

    gem = GeminiLLMClient(settings=settings, client=_FakeGenaiClient(create))
    with pytest.raises(LLMEmptyOutputError):
        gem.generate_structured(
            call_type=CallType.TRIAGE,
            prompt="x",
            schema=TriageLLMOutput,
        )


def test_gemini_blocked_status(settings):
    def create(**_kwargs):
        return SimpleNamespace(
            output_text='{"language":"en"}',
            status="blocked_safety",
            finish_reason="safety",
            usage=None,
            steps=[],
        )

    gem = GeminiLLMClient(settings=settings, client=_FakeGenaiClient(create))
    with pytest.raises(LLMBlockedError):
        gem.generate_structured(
            call_type=CallType.TRIAGE,
            prompt="x",
            schema=TriageLLMOutput,
        )


def test_gemini_invalid_json(settings):
    def create(**_kwargs):
        return SimpleNamespace(
            output_text='{"language":"en","types":[],"danger_level":"low",'
            '"minor_flag":false,"selfharm_flag":false,"unsure":false}',
            status="completed",
            finish_reason="stop",
            usage=None,
            steps=[],
        )

    gem = GeminiLLMClient(settings=settings, client=_FakeGenaiClient(create))
    with pytest.raises(LLMInvalidJSONError):
        gem.generate_structured(
            call_type=CallType.TRIAGE,
            prompt="x",
            schema=TriageLLMOutput,
        )


def test_gemini_retries_once_then_succeeds(settings):
    calls = {"n": 0}
    payload = _triage().model_dump_json()

    def create(**_kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("deadline exceeded")
        return SimpleNamespace(
            output_text=payload,
            status="completed",
            finish_reason="stop",
            usage=None,
            steps=[],
        )

    gem = GeminiLLMClient(settings=settings, client=_FakeGenaiClient(create))
    out = gem.generate_structured(
        call_type=CallType.TRIAGE,
        prompt="x",
        schema=TriageLLMOutput,
    )
    assert out.danger_level == DangerLevel.MEDIUM
    assert calls["n"] == 2
    assert len(gem.metrics) == 2
    assert gem.metrics[0].error_type == "timeout"


def test_gemini_requires_api_key_without_injected_client(settings, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings.gemini_api_key = None
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        GeminiLLMClient(settings=settings)
