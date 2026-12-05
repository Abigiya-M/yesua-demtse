"""Adapters between pipeline models and the web client (web/src/api/client.ts)."""

from __future__ import annotations

from typing import Any, Literal

from app.schemas import (
    DangerLevel,
    ReplyPayload,
    ServiceEntry,
    ServiceKind,
    ServiceStatus,
    WebMessageResponse,
    WebSource,
)

WebServiceType = Literal[
    "shelter",
    "one_stop_center",
    "police_gender_desk",
    "health_facility",
    "hotline",
]

KIND_TO_WEB_TYPE: dict[ServiceKind, WebServiceType | None] = {
    ServiceKind.SHELTER: "shelter",
    ServiceKind.ONE_STOP_CENTER: "one_stop_center",
    ServiceKind.POLICE_STATION: "police_gender_desk",
    ServiceKind.GENDER_DESK: "police_gender_desk",
    ServiceKind.HOSPITAL: "health_facility",
    ServiceKind.HEALTH_CENTER: "health_facility",
    ServiceKind.HOTLINE: "hotline",
    ServiceKind.LEGAL_AID: None,  # not in web ServiceType filter set
}

WEB_OPTION_IDS = ("know_rights", "find_shelter", "legal_volunteer", "get_help")

OPTION_TO_PIPELINE = {
    "find_shelter": "shelter",
    "legal_volunteer": "human",
    "get_help": "human",
    "know_rights": "know_rights",
    "find_help": "find_help",
}


def kind_to_web_type(kind: ServiceKind) -> WebServiceType | None:
    return KIND_TO_WEB_TYPE.get(kind)


def service_to_web(entry: ServiceEntry, lang: Literal["am", "en"] = "en") -> dict[str, Any] | None:
    """Map a verified ServiceEntry to the web Service shape. Shelters never get addresses."""
    web_type = kind_to_web_type(entry.kind)
    if web_type is None:
        return None
    if not entry.town_id and entry.kind != ServiceKind.HOTLINE:
        return None
    # Web Service.town is required for directory cards; skip town-less hotlines.
    if not entry.town_id:
        return None

    status = entry.status.value
    if status == ServiceStatus.CLOSED.value:
        return None
    if status not in {"open", "full", "unknown"}:
        status = "unknown"

    name = entry.name_am if lang == "am" else entry.name_en
    address = None
    if entry.kind != ServiceKind.SHELTER:
        address = entry.address_text

    sample = bool(
        (entry.verified_by and "synthetic" in entry.verified_by.lower())
        or (entry.name_en and "synthetic" in entry.name_en.lower())
    )

    return {
        "entry_id": entry.id,
        "name": name,
        "type": web_type,
        "town": entry.town_id,
        "address": address,
        "phone": entry.phone,
        "hours": entry.hours_text or "",
        "serves": entry.serves or "",
        "status": status,
        "verified_by": entry.verified_by or "",
        "last_verified": str(entry.last_verified) if entry.last_verified else "",
        "sample": sample,
    }


def pipeline_options_to_web(payload: ReplyPayload) -> list[str]:
    """Map pipeline option dicts / emergency flags to web ReplyOption ids."""
    escalate = payload.level == DangerLevel.HIGH or any(
        (o.get("id") if isinstance(o, dict) else None) in {"shelter", "human", "continue"}
        for o in payload.options
    )
    if escalate and payload.level == DangerLevel.HIGH:
        return ["find_shelter", "legal_volunteer", "get_help"]

    ids: list[str] = []
    for opt in payload.options:
        if not isinstance(opt, dict):
            continue
        oid = str(opt.get("id") or "")
        if oid == "shelter":
            ids.append("find_shelter")
        elif oid == "human":
            ids.append("legal_volunteer")
        elif oid in WEB_OPTION_IDS:
            ids.append(oid)
        elif oid in {"rights", "know_rights"}:
            ids.append("know_rights")
    # Default survivor options when playbook has none.
    if not ids:
        ids = ["know_rights", "find_shelter", "legal_volunteer"]
    # Dedupe preserving order
    seen: set[str] = set()
    out: list[str] = []
    for i in ids:
        if i not in seen and i in WEB_OPTION_IDS:
            seen.add(i)
            out.append(i)
    return out


def to_web_message(payload: ReplyPayload) -> WebMessageResponse:
    escalate = payload.level == DangerLevel.HIGH or payload.needs_human and any(
        isinstance(o, dict) and o.get("id") in {"shelter", "human"} for o in payload.options
    )
    if payload.level == DangerLevel.HIGH:
        escalate = True

    sources: list[WebSource] = []
    for src in payload.sources:
        sources.append(
            WebSource(
                title=src.source if hasattr(src, "source") else str(getattr(src, "label_en", "")),
                article=getattr(src, "fact_id", None),
                date=str(src.version_date) if getattr(src, "version_date", None) else None,
            )
        )
        # Prefer fact title when present on citation-like objects
        if hasattr(src, "fact_id") and hasattr(src, "source"):
            sources[-1] = WebSource(
                title=src.source,
                article=src.fact_id,
                date=str(src.version_date) if src.version_date is not None else None,
            )

    return WebMessageResponse(
        session_id=payload.session_id or "",
        reply=payload.reply or "",
        level=payload.level,
        escalate=escalate,
        sources=sources,
        options=pipeline_options_to_web(payload),
    )


def normalize_inbound_option(option: str | None) -> str | None:
    if not option:
        return None
    return OPTION_TO_PIPELINE.get(option, option)
