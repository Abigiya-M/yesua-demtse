"""Language / script detection tests."""

from __future__ import annotations

import pytest

from app.language import detect, geez_share
from app.llm import FakeLLMClient, LLMTimeoutError
from app.schemas import LangLLMOutput


def test_geez_share_high_for_fidel():
    text = "እኔ አሁን እርዳታ እፈልጋለሁ"
    assert geez_share(text) > 0.5


def test_geez_share_zero_for_english():
    assert geez_share("I need help tonight") == 0.0


def test_detect_fidel_amharic_without_llm(settings):
    result = detect("ቤቴ ውስጥ አለኝ እና እፈራለሁ", settings=settings)
    assert result == "am"


def test_detect_latin_calls_llm_for_en(settings):
    llm = FakeLLMClient({"lang": LangLLMOutput(language="en")})
    result = detect("I need information about my rights", llm=llm, settings=settings)
    assert result == "en"
    assert llm.recorded_inputs[0]["call_type"] == "lang"
    assert "I need information" in llm.recorded_inputs[0]["prompt"]


def test_detect_latin_am_from_llm(settings):
    llm = FakeLLMClient({"lang": LangLLMOutput(language="latin_am")})
    result = detect("ene erdata efelgalehu ahun", llm=llm, settings=settings)
    assert result == "latin_am"


def test_detect_llm_failure_falls_back_to_latin_am(settings):
    llm = FakeLLMClient([LLMTimeoutError("deadline")])
    result = detect("mixed maybe amharic typed", llm=llm, settings=settings)
    assert result == "latin_am"


def test_detect_without_llm_defaults_latin_am_for_latin(settings):
    assert detect("hello world", settings=settings) == "latin_am"


def test_lang_prompt_file_exists(settings):
    from app.prompts_loader import load_prompt

    text = load_prompt("lang", settings=settings)
    assert "{{cleaned_message}}" in text
    assert "latin_am" in text
