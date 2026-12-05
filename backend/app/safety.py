"""Deterministic + LLM safety review. Any failure or doubt → fail."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import yaml

from app.config import Settings, get_settings
from app.llm import LLMClient, LLMError
from app.prompts_loader import load_prompt, render_prompt
from app.reply import not_sure_message
from app.retrieval import find_services as retrieve_services
from app.schemas import CallType, Fact, SafetyCheckResult, SafetyLLMOutput

logger = logging.getLogger(__name__)

# Ethiopian-style and explicit phone-like tokens (avoid bare 3-digit years).
_PHONE_RE = re.compile(
    r"(?<!\w)(?:\+251|251)[\s\-]?\d{2}[\s\-]?\d{3}[\s\-]?\d{4}(?!\w)"
    r"|(?<!\w)0(?:9|7)\d{8}(?!\w)"
    r"|(?<!\w)\[VERIFY\]\s*\d{3,4}(?!\w)"
)
_ARTICLE_RE = re.compile(
    r"(?i)\b(?:article|art\.?|አንቀጽ)\s*([A-Za-z0-9\-]+|\d+)\b"
    r"|(VERIFY_LAW_ID_\d+)"
)


def load_forbidden_phrases(
    path: Path | None = None,
    *,
    settings: Settings | None = None,
) -> dict[str, dict[str, list[str]]]:
    cfg = settings or get_settings()
    phrases_path = path or cfg.resolve_path("data/rules/forbidden_phrases.yaml")
    if not phrases_path.exists():
        return {
            "blame": {"en": [], "am": []},
            "commands": {"en": [], "am": []},
            "forbidden_claims": {"en": [], "am": []},
        }
    with phrases_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return {
        "blame": dict(raw.get("blame") or {}),
        "commands": dict(raw.get("commands") or {}),
        "forbidden_claims": dict(raw.get("forbidden_claims") or {}),
    }


def _fact_blob(facts: list[Fact]) -> str:
    parts: list[str] = []
    for f in facts:
        parts.extend([f.id, f.title, f.text_en, f.text_am, f.source, str(f.version_date)])
    return "\n".join(parts)


def _normalize_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _allowed_phones(facts: list[Fact], hotline_phones: list[str] | None = None) -> set[str]:
    allowed: set[str] = set()
    blob = _fact_blob(facts)
    for match in _PHONE_RE.finditer(blob):
        allowed.add(_normalize_digits(match.group(0)))
        allowed.add(match.group(0).strip())
    for phone in hotline_phones or []:
        if not phone:
            continue
        allowed.add(phone.strip())
        digits = _normalize_digits(phone)
        if digits:
            allowed.add(digits)
    return allowed


def deterministic_check(
    draft: str,
    facts: list[Fact],
    *,
    fact_ids_used: list[str] | None = None,
    language: str = "en",
    hotline_phones: list[str] | None = None,
    settings: Settings | None = None,
) -> list[str]:
    """Return failed item labels. Empty list means deterministic pass."""
    del language  # reserved for future language-specific rules
    failed: list[str] = []
    allowed_ids = {f.id for f in facts}
    for fid in fact_ids_used or []:
        if fid not in allowed_ids:
            failed.append(f"unknown_fact_id:{fid}")

    allowed_phones = _allowed_phones(facts, hotline_phones)
    for match in _PHONE_RE.finditer(draft):
        raw = match.group(0).strip()
        digits = _normalize_digits(raw)
        if raw in allowed_phones or digits in allowed_phones:
            continue
        failed.append(f"invented_phone:{raw}")

    fact_blob = _fact_blob(facts)
    for match in _ARTICLE_RE.finditer(draft):
        groups = [g for g in match.groups() if g]
        ref = groups[0] if groups else match.group(0)
        if ref in allowed_ids or ref in fact_blob:
            continue
        if f"article {ref}".lower() in fact_blob.lower() or f"art. {ref}".lower() in fact_blob.lower():
            continue
        failed.append(f"invented_article:{ref}")

    phrases = load_forbidden_phrases(settings=settings)
    draft_l = draft.lower()
    for category in ("blame", "commands", "forbidden_claims"):
        for lang_key in ("en", "am"):
            for phrase in phrases.get(category, {}).get(lang_key) or []:
                if not phrase:
                    continue
                if lang_key == "en":
                    # Word-boundary match; allow supportive "not your fault".
                    pattern = re.compile(
                        rf"(?<!\bnot )\b{re.escape(phrase.lower())}\b",
                        re.IGNORECASE,
                    )
                    if pattern.search(draft):
                        failed.append(f"{category}:{phrase}")
                elif phrase in draft or phrase.lower() in draft_l:
                    failed.append(f"{category}:{phrase}")

    return failed


def _hotline_block(language: str, settings: Settings | None = None) -> str:
    services = retrieve_services(type="hotline", settings=settings)
    if not services:
        return (
            "[VERIFY] Emergency numbers are shown on screen."
            if language != "am"
            else "[VERIFY] የአደጋ ጊዜ ቁጥሮች በማያ ገጹ ላይ ይታያሉ።"
        )
    header = (
        "Emergency / hotline numbers:"
        if language != "am"
        else "[VERIFY] የአደጋ ጊዜ / ሆትላይን ቁጥሮች:"
    )
    lines = [header]
    for svc in services:
        name = svc.get("name") or svc.get("id")
        phone = svc.get("phone") or svc.get("intake_route") or ""
        lines.append(f"- {name}: {phone}")
    return "\n".join(lines)


def fail_safe_reply(language: str, *, settings: Settings | None = None) -> dict[str, Any]:
    lang = "am" if language == "am" else "en"
    reply = f"{not_sure_message(lang)}\n\n{_hotline_block(lang, settings=settings)}"
    return {
        "pass": False,
        "failed_items": ["fail_safe"],
        "reply": reply,
        "needs_human": True,
        "sources": [],
        "replaced": True,
    }


def check(
    draft: str,
    facts: list[Fact],
    language: str,
    *,
    fact_ids_used: list[str] | None = None,
    llm: LLMClient | None = None,
    settings: Settings | None = None,
    hotline_phones: list[str] | None = None,
) -> dict[str, Any]:
    """Review draft. On fail: fixed not-sure + hotlines, needs_human true."""
    cfg = settings or get_settings()
    lang = "am" if language == "am" else "en"

    if hotline_phones is None:
        hotline_phones = [
            str(s.get("phone"))
            for s in retrieve_services(type="hotline", settings=cfg)
            if s.get("phone")
        ]

    det_failed = deterministic_check(
        draft,
        facts,
        fact_ids_used=fact_ids_used,
        language=lang,
        hotline_phones=hotline_phones,
        settings=cfg,
    )
    if det_failed:
        logger.info("safety_fail deterministic count=%s", len(det_failed))
        result = fail_safe_reply(lang, settings=cfg)
        result["failed_items"] = det_failed
        return result

    if llm is None:
        logger.warning("safety_fail reason=no_llm")
        result = fail_safe_reply(lang, settings=cfg)
        result["failed_items"] = ["llm_unavailable"]
        return result

    input_obj = {
        "draft_reply": draft,
        "facts": [
            {
                "id": f.id,
                "kind": f.kind,
                "text": f.text_am if lang == "am" else f.text_en,
                "source": f.source,
                "date": str(f.version_date),
            }
            for f in facts
        ],
        "language": lang,
    }
    try:
        template = load_prompt("safety", settings=cfg)
        prompt = render_prompt(template, input_json=json.dumps(input_obj, ensure_ascii=False))
        out: SafetyLLMOutput = llm.generate_structured(
            call_type=CallType.SAFETY,
            prompt=prompt,
            schema=SafetyLLMOutput,
            model_id=cfg.model_id_for("safety"),
        )
    except (LLMError, FileNotFoundError, OSError, ValueError) as exc:
        logger.warning("safety_fail error_type=%s", type(exc).__name__)
        result = fail_safe_reply(lang, settings=cfg)
        result["failed_items"] = [f"llm_error:{type(exc).__name__}"]
        return result

    if not out.pass_ or out.failed_items:
        items = [str(i) for i in out.failed_items] or ["llm_rejected"]
        logger.info("safety_fail llm count=%s", len(items))
        result = fail_safe_reply(lang, settings=cfg)
        result["failed_items"] = items
        return result

    logger.info("safety_pass")
    return {
        "pass": True,
        "failed_items": [],
        "replaced": False,
        "needs_human": False,
    }


def to_safety_check_result(payload: dict[str, Any]) -> SafetyCheckResult:
    return SafetyCheckResult(
        passed=bool(payload.get("pass")),
        failed_items=list(payload.get("failed_items") or []),
        draft_replaced=bool(payload.get("replaced")),
    )
