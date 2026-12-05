"""Shared pytest fixtures (offline — FakeLLMClient only)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import reload_settings
from app.main import app
from app.llm import FakeLLMClient
from app.schemas import (
    DangerLevel,
    LangLLMOutput,
    LanguageCode,
    ReplyLLMOutput,
    SafetyLLMOutput,
    TriageLLMOutput,
    CaseType,
)


@pytest.fixture
def settings(tmp_path, monkeypatch):
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        """
models:
  triage_model: "test-triage-exact-id"
  reply_model: "test-reply-exact-id"
  safety_model: "test-safety-exact-id"
  lang_model: "test-lang-exact-id"
call_settings:
  triage:
    temperature: 0.0
    thinking_level: "minimal"
  reply:
    temperature: 0.2
    thinking_level: "low"
  safety:
    temperature: 0.0
    thinking_level: "minimal"
  lang:
    temperature: 0.0
    thinking_level: "minimal"
llm:
  timeout_seconds: 6
  max_retries: 1
  store_interactions: false
gemini_safety_settings:
  - type: "hate_speech"
    threshold: "block_only_high"
language:
  geez_share_threshold: 0.15
privacy:
  name_list: ["Abebe", "Almaz"]
""",
        encoding="utf-8",
    )
    # Clear live .env overrides so unit tests see fixture config only.
    for key in (
        "GEMINI_API_KEY",
        "TRIAGE_MODEL",
        "REPLY_MODEL",
        "SAFETY_MODEL",
        "LANG_MODEL",
        "EMBEDDING_MODEL",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("CONFIG_PATH", str(cfg))
    return reload_settings(cfg)


@pytest.fixture
def client(settings):
    return TestClient(app)


@pytest.fixture
def sample_triage() -> TriageLLMOutput:
    return TriageLLMOutput(
        language=LanguageCode.EN,
        types=[CaseType.DOMESTIC_VIOLENCE],
        danger_level=DangerLevel.MEDIUM,
        minor_flag=False,
        selfharm_flag=False,
        unsure=False,
    )


@pytest.fixture
def fake_llm(sample_triage) -> FakeLLMClient:
    return FakeLLMClient(
        {
            "triage": sample_triage,
            "lang": LangLLMOutput(language="en"),
            "reply": ReplyLLMOutput(reply="You are not alone.", fact_ids_used=[], needs_human=False),
            "safety": SafetyLLMOutput(**{"pass": True, "failed_items": [], "note": "ok"}),
        }
    )
