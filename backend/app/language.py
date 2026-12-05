"""Script and language detection for Amharic (fidel), Latin-typed Amharic, and English.

The user's language_setting controls only the reply language — not detection.
"""

from __future__ import annotations

import logging
import re
from typing import Literal

from app.config import Settings, get_settings
from app.llm import LLMClient, LLMError
from app.prompts_loader import load_prompt, render_prompt
from app.schemas import CallType, LangLLMOutput, LanguageCode

logger = logging.getLogger(__name__)

DetectedLanguage = Literal["am", "en", "latin_am"]

# Ge'ez / Ethiopic syllable range (Amharic fidel).
_GEEZ_RE = re.compile(r"[\u1200-\u137F]")
_LETTER_RE = re.compile(r"[A-Za-z\u1200-\u137F]")


def geez_share(text: str) -> float:
    """Fraction of letter-like characters that are in the Ge'ez range."""
    letters = _LETTER_RE.findall(text or "")
    if not letters:
        return 0.0
    geez = sum(1 for ch in letters if _GEEZ_RE.match(ch))
    return geez / len(letters)


def detect(
    text: str,
    *,
    llm: LLMClient | None = None,
    settings: Settings | None = None,
) -> DetectedLanguage:
    """Return \"am\" | \"en\" | \"latin_am\".

    If Ge'ez share passes the configured threshold → \"am\".
    Otherwise call the LLM with prompts/lang.txt to choose \"en\" or \"latin_am\".
    On LLM failure: fail safe to \"latin_am\" (spec: if unsure, latin_am).
    """
    cfg = settings or get_settings()
    share = geez_share(text)
    threshold = cfg.language.geez_share_threshold

    if share >= threshold:
        logger.info(
            "language_detect result=am geez_share=%.3f threshold=%.3f",
            share,
            threshold,
        )
        return "am"

    if llm is None:
        # Without an LLM, treat Latin script conservatively as latin_am when unsure.
        logger.info(
            "language_detect result=latin_am reason=no_llm geez_share=%.3f",
            share,
        )
        return "latin_am"

    try:
        template = load_prompt("lang", settings=cfg)
        prompt = render_prompt(template, cleaned_message=text)
        result = llm.generate_structured(
            call_type=CallType.LANG,
            prompt=prompt,
            schema=LangLLMOutput,
            model_id=cfg.model_id_for("lang"),
        )
        lang = result.language
        if lang not in ("en", "latin_am"):
            lang = "latin_am"
        logger.info(
            "language_detect result=%s geez_share=%.3f via=llm",
            lang,
            share,
        )
        return lang  # type: ignore[return-value]
    except (LLMError, FileNotFoundError, OSError) as exc:
        logger.warning(
            "language_detect fallback=latin_am error_type=%s",
            type(exc).__name__,
        )
        return "latin_am"


def to_language_code(value: DetectedLanguage | str) -> LanguageCode:
    return LanguageCode(value)
