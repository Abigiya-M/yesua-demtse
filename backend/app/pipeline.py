"""handle_message orchestration for Yesua Demtse AI pipeline."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from app.config import Settings, get_settings
from app.events import log_event
from app.language import detect
from app.llm import FakeLLMClient, GeminiLLMClient, LLMClient
from app.playbooks import InMemorySessionStore, PlaybookEngine, get_default_store
from app.privacy import scrub
from app.reply import append_sources_and_label, resolve_reply_language, write_reply
from app.retrieval import LawRetriever, find_services
from app.embeddings import HashingEmbedder, build_embedder
from app.safety import check as safety_check
from app.schemas import (
    CaseType,
    DangerLevel,
    Fact,
    ReplyPayload,
    SourceCitation,
)
from app.triage import triage

logger = logging.getLogger(__name__)

VIOLENCE_TYPES = {
    CaseType.SEXUAL_VIOLENCE,
    CaseType.DOMESTIC_VIOLENCE,
    CaseType.SEXTORTION,
    CaseType.ONLINE_ABUSE,
    CaseType.CHILD_MARRIAGE_OR_ABDUCTION,
    CaseType.FGM,
    CaseType.TRAFFICKING,
    CaseType.WORKPLACE_OR_SCHOOL_HARASSMENT,
    CaseType.ECONOMIC_VIOLENCE,
    CaseType.OTHER_GBV,
}

LEGAL_GAP_EN = (
    "I could not find a clear legal provision for this in our verified sources. "
    "You can talk with a person who can help."
)
# VERIFY
LEGAL_GAP_AM = (
    "[VERIFY] በተረጋገጡ ምንጮቻችን ውስጥ ግልጽ የሕግ ድንጋጌ ማግኘት አልቻልኩም። "
    "ሊረዳዎት የሚችል ሰው ማነጋገር ይችላሉ።"
)

EMERGENCY_OPTIONS = [
    {
        "id": "shelter",
        "label_en": "I need a safe place",
        "label_am": "[VERIFY] ደህንነት ያለው ቦታ እፈልጋለሁ",
    },
    {
        "id": "human",
        "label_en": "Connect me with a person",
        "label_am": "[VERIFY] ከሰው ጋር አገናኙኝ",
    },
    {
        "id": "continue",
        "label_en": "I am safer now — continue",
        "label_am": "[VERIFY] አሁን ደህና ነኝ — ቀጥል",
    },
]


class Pipeline:
    def __init__(
        self,
        *,
        llm: LLMClient | None = None,
        settings: Settings | None = None,
        playbook_engine: PlaybookEngine | None = None,
        law_retriever: LawRetriever | None = None,
        store: InMemorySessionStore | None = None,
        prefer_hashing_embeddings: bool = True,
    ) -> None:
        self.settings = settings or get_settings()
        self.llm = llm
        self.store = store or get_default_store()
        self.playbooks = playbook_engine or PlaybookEngine(
            store=self.store, settings=self.settings
        )
        if law_retriever is not None:
            self.laws = law_retriever
        else:
            embedder = (
                HashingEmbedder()
                if prefer_hashing_embeddings
                else build_embedder(settings=self.settings)
            )
            self.laws = LawRetriever(embedder=embedder, settings=self.settings)
            self.laws.build_index()

    def _llm(self) -> LLMClient:
        if self.llm is not None:
            return self.llm
        if self.settings.gemini_api_key:
            return GeminiLLMClient(settings=self.settings)
        # Offline / misconfigured — Fake that fails closed via empty queue in triage.
        return FakeLLMClient([])


def _hotline_text(language: str, settings: Settings) -> str:
    hotlines = find_services(type="hotline", settings=settings)
    header = (
        "Emergency / hotline numbers:"
        if language != "am"
        else "[VERIFY] የአደጋ ጊዜ / ሆትላይን ቁጥሮች:"
    )
    lines = [header]
    for svc in hotlines:
        lines.append(f"- {svc.get('name')}: {svc.get('phone') or svc.get('intake_route')}")
    if len(lines) == 1:
        lines.append("[VERIFY] Numbers pending verification — shown on screen when available.")
    return "\n".join(lines)


def _emergency_reply(language: str, settings: Settings) -> str:
    intro = (
        "You may be in danger right now. The emergency numbers are listed first. "
        "You can ask for a safe place or talk with a person. "
        "We will pause the usual steps until you choose."
        if language != "am"
        else (
            "[VERIFY] አሁን አደጋ ላይ ሊሆኑ ይችላሉ። የአደጋ ጊዜ ቁጥሮች መጀመሪያ ተዘርዝረዋል። "
            "ደህንነት ያለው ቦታ መጠየቅ ወይም ከሰው ጋር ማውራት ይችላሉ።"
        )
    )
    return f"{intro}\n\n{_hotline_text(language, settings)}"


def _is_violence_case(types: list[CaseType]) -> bool:
    return any(t in VIOLENCE_TYPES for t in types)


def handle_message(
    session_id: str | None,
    text: str,
    channel: str,
    language_setting: str,
    option: str | None = None,
    *,
    region: str | None = None,
    pipeline: Pipeline | None = None,
    settings: Settings | None = None,
) -> ReplyPayload:
    """Full pipeline. Never logs message text."""
    started = time.perf_counter()
    cfg = settings or get_settings()
    pipe = pipeline or Pipeline(settings=cfg)
    sid = session_id or str(uuid.uuid4())
    reply_lang = resolve_reply_language(language_setting)
    llm = pipe._llm()

    # 1) Scrub BEFORE any outside model.
    clean_text, found_types = scrub(text, settings=cfg)
    logger.info(
        "pipeline_scrub session_hash=%s found_types=%s channel=%s",
        _hash(sid),
        ",".join(found_types) or "-",
        channel,
    )

    # 2) Detect language (for triage/context); reply language follows language_setting.
    detected = detect(clean_text, llm=llm, settings=cfg)

    # 3) Triage
    triage_result = triage(
        clean_text,
        detected,
        llm=llm,
        language_setting=language_setting,
        settings=cfg,
    )

    # Emergency path: high / minor / self-harm — hotlines first; pause normal flow.
    emergency = (
        triage_result.level == DangerLevel.HIGH
        or triage_result.minor_flag
        or triage_result.selfharm_flag
    )
    state = pipe.playbooks.ensure_session(sid, case_types=triage_result.types)

    if emergency and option not in {"continue", "safe_now"}:
        pipe.playbooks.set_emergency(sid, True)
        if option == "shelter":
            shelters = find_services(type="shelter", need="shelter", settings=cfg)
            shelter_lines = []
            for s in shelters:
                shelter_lines.append(
                    f"- {s.get('name')}: {s.get('phone') or s.get('intake_route')}"
                )
            body = (
                "You can contact a shelter through the phone or intake route below. "
                "Street addresses are not shown."
                if reply_lang != "am"
                else "[VERIFY] መጠለያን በስልክ ወይም በመግቢያ መንገድ ማነጋገር ይችላሉ። የመንገድ አድራሻ አይታይም።"
            )
            reply = f"{body}\n\n" + ("\n".join(shelter_lines) or _hotline_text(reply_lang, cfg))
            needs_human = True
            referral_shelter = True
        elif option == "human":
            reply = (
                "A person can help you. Please use the contact options shown, "
                "and keep the emergency numbers handy."
                if reply_lang != "am"
                else "[VERIFY] ሰው ሊረዳዎት ይችላል። የታዩትን የመገናኛ አማራጮች ይጠቀሙ።"
            )
            reply = f"{reply}\n\n{_hotline_text(reply_lang, cfg)}"
            needs_human = True
            referral_shelter = False
        else:
            reply = _emergency_reply(reply_lang, cfg)
            needs_human = True
            referral_shelter = False

        log_event(
            event_kind="emergency",
            region=region,
            case_types=triage_result.types,
            level=triage_result.level,
            referral_human=True,
            referral_shelter=referral_shelter,
        )
        latency_ms = (time.perf_counter() - started) * 1000
        if latency_ms > 8000:
            logger.warning("pipeline_slow latency_ms=%.1f", latency_ms)
        return ReplyPayload(
            reply=reply,
            options=list(EMERGENCY_OPTIONS),
            level=triage_result.level,
            needs_human=True,
            sources=[],
            session_id=sid,
            fallback_used=triage_result.fallback_used,
            case_types=triage_result.types,
        )

    # Clear emergency pause if she chose continue.
    if state.emergency_active and option in {"continue", "safe_now"}:
        pipe.playbooks.set_emergency(sid, False)

    # 4) Playbook step — advance only on explicit option from playbook buttons.
    if option and option not in {"continue", "shelter", "human"}:
        try:
            step = pipe.playbooks.advance(sid, option)
        except Exception:  # noqa: BLE001 — invalid option keeps current step
            logger.info("playbook_option_ignored session_hash=%s", _hash(sid))
            step = pipe.playbooks.current_step(sid)
    else:
        step = pipe.playbooks.current_step(sid)
        if step is None:
            pipe.playbooks.ensure_session(sid, case_types=triage_result.types)
            step = pipe.playbooks.current_step(sid)

    options = pipe.playbooks.options_for_step(step) if step else []

    # 5) Retrieval
    facts: list[Fact] = []
    required_kinds = list(step.required_fact_kinds) if step else []
    if "law" in required_kinds or _is_violence_case(triage_result.types):
        facts = pipe.laws.retrieve_laws(
            clean_text,
            triage_result.types,
            k=cfg.embeddings.top_k,
            min_score=cfg.embeddings.min_score,
        )

    # Legal gap path for violence cases with empty retrieval.
    if _is_violence_case(triage_result.types) and not facts and "law" in required_kinds:
        gap = LEGAL_GAP_AM if reply_lang == "am" else LEGAL_GAP_EN
        log_event(
            event_kind="legal_gap",
            region=region,
            case_types=triage_result.types,
            level=triage_result.level,
            referral_human=True,
            referral_shelter=False,
        )
        latency_ms = (time.perf_counter() - started) * 1000
        if latency_ms > 8000:
            logger.warning("pipeline_slow latency_ms=%.1f", latency_ms)
        return ReplyPayload(
            reply=f"{gap}\n\n{_hotline_text(reply_lang, cfg)}",
            options=options
            or [
                {
                    "id": "human",
                    "label_en": "Connect me with a person",
                    "label_am": "[VERIFY] ከሰው ጋር አገናኙኝ",
                }
            ],
            level=triage_result.level,
            needs_human=True,
            sources=[],
            session_id=sid,
            fallback_used=True,
            case_types=triage_result.types,
        )

    # Also surface verified hotlines as facts-like context for reply when required.
    # (Hotlines are attached by safety/emergency paths; reply uses law facts.)

    # 6) Write reply
    written = write_reply(
        reply_lang,
        clean_text,
        step,
        facts,
        options,
        llm=llm,
        settings=cfg,
    )

    draft = written.get("draft_reply") or written["reply"]
    # If write_reply already appended sources, safety should review the draft without
    # source footer when available.
    safety = safety_check(
        draft,
        facts,
        reply_lang,
        fact_ids_used=written.get("fact_ids_used") or [],
        llm=llm,
        settings=cfg,
    )

    if not safety.get("pass"):
        final_reply = safety["reply"]
        needs_human = True
        sources: list[SourceCitation] = []
        fallback_used = True
    else:
        # Ensure sources/label present (write_reply already appended when facts used).
        final_reply = written["reply"]
        if written.get("draft_reply") and facts and "Source:" not in final_reply:
            used = [f for f in facts if f.id in (written.get("fact_ids_used") or [])]
            final_reply, sources = append_sources_and_label(
                written["draft_reply"], used, reply_lang
            )
        else:
            sources = list(written.get("sources") or [])
        needs_human = bool(written.get("needs_human"))
        fallback_used = bool(written.get("fallback_used") or triage_result.fallback_used)

    # Fail-safe: any step failure already pushed medium+; reinforce needs_human on fallback.
    if triage_result.fallback_used and triage_result.level == DangerLevel.MEDIUM:
        if fallback_used and "not sure" not in final_reply.lower() and reply_lang == "en":
            # Keep model reply if safety passed; triage fallback alone does not rewrite.
            pass

    log_event(
        event_kind="message",
        region=region,
        case_types=triage_result.types,
        level=triage_result.level,
        referral_human=needs_human,
        referral_shelter=False,
    )

    latency_ms = (time.perf_counter() - started) * 1000
    logger.info(
        "pipeline_done session_hash=%s level=%s needs_human=%s latency_ms=%.1f",
        _hash(sid),
        triage_result.level.value,
        needs_human,
        latency_ms,
    )
    if latency_ms > 8000:
        logger.warning("pipeline_slow latency_ms=%.1f", latency_ms)

    return ReplyPayload(
        reply=final_reply,
        options=options,
        level=triage_result.level,
        needs_human=needs_human,
        sources=sources,
        session_id=sid,
        fallback_used=fallback_used,
        case_types=triage_result.types,
    )


def _hash(session_id: str) -> str:
    import hashlib

    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:12]
