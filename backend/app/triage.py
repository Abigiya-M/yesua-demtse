"""Rules + LLM triage. Code rules can only RAISE danger level."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from rapidfuzz import fuzz

from app.config import Settings, get_settings
from app.llm import LLMClient, LLMError
from app.prompts_loader import load_prompt, render_prompt
from app.schemas import (
    CallType,
    CaseType,
    DangerLevel,
    LanguageCode,
    TriageLLMOutput,
    TriageResult,
)

logger = logging.getLogger(__name__)


@dataclass
class RuleHit:
    rule_id: str
    level: DangerLevel
    types: list[CaseType] = field(default_factory=list)
    keyword: str = ""
    minor_flag: bool = False
    selfharm_flag: bool = False


@dataclass
class DangerRules:
    fuzzy_threshold: int
    rules: list[dict[str, Any]]


def load_danger_rules(path: Path | None = None, settings: Settings | None = None) -> DangerRules:
    cfg = settings or get_settings()
    rules_path = path or cfg.resolve_path(cfg.rules_path)
    with rules_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return DangerRules(
        fuzzy_threshold=int(raw.get("fuzzy_threshold", 85)),
        rules=list(raw.get("rules") or []),
    )


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _script_bucket(language: str | LanguageCode | None) -> str:
    if language is None:
        return "en"
    value = language.value if isinstance(language, LanguageCode) else str(language)
    if value == "am":
        return "am"
    if value == "latin_am":
        return "latin_am"
    return "en"


def apply_rules(
    clean_text: str,
    *,
    language: str | LanguageCode | None = None,
    rules: DangerRules | None = None,
    settings: Settings | None = None,
) -> list[RuleHit]:
    """Exact and fuzzy keyword matches across en / am / latin_am keyword lists."""
    danger_rules = rules or load_danger_rules(settings=settings)
    text_norm = _normalize(clean_text)
    if not text_norm:
        return []

    preferred = _script_bucket(language)
    # Always scan all three writing forms so mixed messages still match.
    order = [preferred] + [b for b in ("en", "am", "latin_am") if b != preferred]

    hits: list[RuleHit] = []
    seen: set[str] = set()

    for rule in danger_rules.rules:
        rule_id = str(rule.get("id") or "")
        level = DangerLevel(rule.get("level", "medium"))
        types = [CaseType(t) for t in (rule.get("types") or [])]
        minor_flag = bool(rule.get("minor_flag", False))
        selfharm_flag = bool(rule.get("selfharm_flag", False))
        keywords_by_form = rule.get("keywords") or {}

        matched_kw: str | None = None
        for form in order:
            for kw in keywords_by_form.get(form) or []:
                kw_norm = _normalize(str(kw))
                if not kw_norm:
                    continue
                if kw_norm in text_norm:
                    matched_kw = kw_norm
                    break
                score = fuzz.partial_ratio(kw_norm, text_norm)
                if score >= danger_rules.fuzzy_threshold:
                    matched_kw = kw_norm
                    break
            if matched_kw:
                break

        if matched_kw and rule_id not in seen:
            seen.add(rule_id)
            hits.append(
                RuleHit(
                    rule_id=rule_id,
                    level=level,
                    types=types,
                    keyword=matched_kw,
                    minor_flag=minor_flag,
                    selfharm_flag=selfharm_flag,
                )
            )

    return hits


def _rule_aggregate(hits: list[RuleHit]) -> tuple[DangerLevel, list[CaseType], bool, bool]:
    if not hits:
        return DangerLevel.LOW, [], False, False
    level = hits[0].level
    types: list[CaseType] = []
    minor = False
    selfharm = False
    for hit in hits:
        level = DangerLevel.max(level, hit.level)
        for t in hit.types:
            if t not in types:
                types.append(t)
        minor = minor or hit.minor_flag
        selfharm = selfharm or hit.selfharm_flag
    return level, types, minor, selfharm


def _fallback_result(rule_hits: list[str] | None = None) -> TriageResult:
    return TriageResult(
        types=[CaseType.NOT_GBV_OR_UNCLEAR],
        level=DangerLevel.MEDIUM,
        minor_flag=False,
        selfharm_flag=False,
        unsure=True,
        rule_hits=list(rule_hits or []),
        fallback_used=True,
    )


def triage(
    clean_text: str,
    language: str | LanguageCode,
    *,
    llm: LLMClient | None = None,
    language_setting: str = "en",
    settings: Settings | None = None,
    rules: DangerRules | None = None,
) -> TriageResult:
    """Run keyword rules then LLM; final level = max(rule, llm). Fail → medium."""
    cfg = settings or get_settings()
    lang_code = (
        language if isinstance(language, LanguageCode) else LanguageCode(str(language))
    )

    hits = apply_rules(clean_text, language=lang_code, rules=rules, settings=cfg)
    rule_level, rule_types, rule_minor, rule_selfharm = _rule_aggregate(hits)
    rule_hit_ids = [h.rule_id for h in hits]

    if llm is None:
        # Rules-only path still fails safe to at least medium when no rule fired? Spec:
        # On any failure (LLM): medium. Rules-only without LLM is a failure of the LLM step.
        logger.warning("triage_fallback reason=no_llm rule_hits=%s", ",".join(rule_hit_ids))
        result = _fallback_result(rule_hit_ids)
        # Rules may still raise above medium.
        result.level = DangerLevel.max(result.level, rule_level)
        result.minor_flag = result.minor_flag or rule_minor
        result.selfharm_flag = result.selfharm_flag or rule_selfharm
        if rule_types:
            result.types = rule_types
        result.detected_language = lang_code
        return result

    try:
        template = load_prompt("triage", settings=cfg)
        prompt = render_prompt(
            template,
            cleaned_message=clean_text,
            language_setting=language_setting if language_setting in ("am", "en") else "en",
        )
        llm_out: TriageLLMOutput = llm.generate_structured(
            call_type=CallType.TRIAGE,
            prompt=prompt,
            schema=TriageLLMOutput,
            model_id=cfg.model_id_for("triage"),
        )
    except (LLMError, FileNotFoundError, OSError, ValueError) as exc:
        logger.warning(
            "triage_fallback error_type=%s rule_hits=%s",
            type(exc).__name__,
            ",".join(rule_hit_ids),
        )
        result = _fallback_result(rule_hit_ids)
        result.level = DangerLevel.max(result.level, rule_level)
        result.minor_flag = result.minor_flag or rule_minor
        result.selfharm_flag = result.selfharm_flag or rule_selfharm
        if rule_types:
            result.types = rule_types
        result.detected_language = lang_code
        return result

    final_level = DangerLevel.max(rule_level, llm_out.danger_level)
    # Merge types: union, preferring concrete GBV types over not_gbv_or_unclear when mixed.
    merged_types: list[CaseType] = []
    for t in list(llm_out.types) + rule_types:
        if t not in merged_types:
            merged_types.append(t)
    if (
        len(merged_types) > 1
        and CaseType.NOT_GBV_OR_UNCLEAR in merged_types
        and any(t != CaseType.NOT_GBV_OR_UNCLEAR for t in merged_types)
    ):
        merged_types = [t for t in merged_types if t != CaseType.NOT_GBV_OR_UNCLEAR]

    result = TriageResult(
        types=merged_types or [CaseType.NOT_GBV_OR_UNCLEAR],
        level=final_level,
        minor_flag=bool(llm_out.minor_flag or rule_minor),
        selfharm_flag=bool(llm_out.selfharm_flag or rule_selfharm),
        unsure=bool(llm_out.unsure),
        rule_hits=rule_hit_ids,
        fallback_used=False,
        detected_language=lang_code,
    )
    logger.info(
        "triage_ok level=%s rule_level=%s llm_level=%s rule_hits=%s "
        "minor=%s selfharm=%s",
        result.level.value,
        rule_level.value,
        llm_out.danger_level.value,
        ",".join(rule_hit_ids) or "-",
        result.minor_flag,
        result.selfharm_flag,
    )
    return result
