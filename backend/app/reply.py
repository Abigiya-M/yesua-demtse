"""Reply writer — LLM draft from playbook step + facts only; code appends sources."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.config import Settings, get_settings
from app.llm import LLMClient, LLMError
from app.prompts_loader import load_prompt, render_prompt
from app.schemas import (
    CallType,
    Fact,
    PlaybookStep,
    ReplyLLMOutput,
    SourceCitation,
)

logger = logging.getLogger(__name__)

# VERIFY Amharic wording with a native speaker / legal reviewer.
LEGAL_LABEL_EN = "This is information, not legal advice."
LEGAL_LABEL_AM = "[VERIFY] ይህ መረጃ ነው እንጂ ሕጋዊ ምክር አይደለም።"

NOT_SURE_EN = (
    "I am not sure I have the right information for this. "
    "You can talk with a person who can help, and the emergency numbers are shown on screen."
)
# VERIFY
NOT_SURE_AM = (
    "[VERIFY] ትክክለኛው መረጃ እንዳለኝ እርግጠኛ አይደለሁም። "
    "ሊረዳዎት የሚችል ሰው ማነጋገር ይችላሉ፣ የአደጋ ጊዜ ቁጥሮችም በማያ ገጹ ላይ ይታያሉ።"
)


def not_sure_message(language: str) -> str:
    return NOT_SURE_AM if language == "am" else NOT_SURE_EN


def legal_label(language: str) -> str:
    return LEGAL_LABEL_AM if language == "am" else LEGAL_LABEL_EN


def _reply_language(language: str) -> str:
    """Map setting/detect codes to reply language (am|en)."""
    return "am" if language in ("am", "latin_am") and language == "am" else (
        "am" if language == "am" else "en"
    )


def resolve_reply_language(language_setting: str) -> str:
    """User language_setting controls reply language only (am|en)."""
    return "am" if language_setting == "am" else "en"


def _fact_payload(fact: Fact, language: str) -> dict[str, Any]:
    text = fact.text_am if language == "am" else fact.text_en
    return {
        "id": fact.id,
        "kind": fact.kind,
        "text": text,
        "source": fact.source,
        "date": str(fact.version_date),
        "title": fact.title,
    }


def _step_payload(step: PlaybookStep | None, language: str) -> dict[str, Any] | None:
    if step is None:
        return None
    return {
        "id": step.id,
        "text": step.text_am if language == "am" else step.text_en,
        "required_fact_kinds": list(step.required_fact_kinds),
    }


def append_sources_and_label(
    reply: str,
    facts_used: list[Fact],
    language: str,
) -> tuple[str, list[SourceCitation]]:
    """Append source, date, and legal-information label in code (not the LLM)."""
    citations: list[SourceCitation] = []
    lines = [reply.rstrip()]
    if facts_used:
        lines.append("")
        for fact in facts_used:
            cite = SourceCitation(
                fact_id=fact.id,
                source=fact.source,
                version_date=fact.version_date,
                label_en=LEGAL_LABEL_EN,
                label_am=LEGAL_LABEL_AM,
            )
            citations.append(cite)
            lines.append(f"Source: {fact.source} ({fact.version_date})")
        lines.append(legal_label(language))
    return "\n".join(lines), citations


def write_reply(
    language: str,
    clean_text: str,
    step: PlaybookStep | None,
    facts: list[Fact],
    options: list[dict[str, Any]],
    *,
    llm: LLMClient | None = None,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Return {reply, fact_ids_used, needs_human, sources, fallback_used, draft_reply?}.

    `language` should be the reply language setting ("am" or "en").
    On LLM failure: fixed not-sure message, needs_human true.
    """
    cfg = settings or get_settings()
    reply_lang = resolve_reply_language(language)

    if llm is None:
        text = not_sure_message(reply_lang)
        logger.warning("reply_fallback reason=no_llm")
        return {
            "reply": text,
            "fact_ids_used": [],
            "needs_human": True,
            "sources": [],
            "fallback_used": True,
        }

    input_obj = {
        "language": reply_lang,
        "user_message": clean_text,
        "playbook_step": _step_payload(step, reply_lang),
        "facts": [_fact_payload(f, reply_lang) for f in facts],
        "options": options,
    }
    try:
        template = load_prompt("reply", settings=cfg)
        prompt = render_prompt(template, input_json=json.dumps(input_obj, ensure_ascii=False))
        out: ReplyLLMOutput = llm.generate_structured(
            call_type=CallType.REPLY,
            prompt=prompt,
            schema=ReplyLLMOutput,
            model_id=cfg.model_id_for("reply"),
        )
    except (LLMError, FileNotFoundError, OSError, ValueError) as exc:
        logger.warning("reply_fallback error_type=%s", type(exc).__name__)
        return {
            "reply": not_sure_message(reply_lang),
            "fact_ids_used": [],
            "needs_human": True,
            "sources": [],
            "fallback_used": True,
        }

    allowed = {f.id: f for f in facts}
    used_ids = [fid for fid in out.fact_ids_used if fid in allowed]
    used_facts = [allowed[fid] for fid in used_ids]
    final_reply, citations = append_sources_and_label(out.reply, used_facts, reply_lang)

    logger.info(
        "reply_ok fact_ids=%s needs_human=%s",
        ",".join(used_ids) or "-",
        out.needs_human,
    )
    return {
        "reply": final_reply,
        "fact_ids_used": used_ids,
        "needs_human": bool(out.needs_human),
        "sources": citations,
        "fallback_used": False,
        "draft_reply": out.reply,
    }
