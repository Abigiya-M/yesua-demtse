"""FastAPI application entrypoint — AI pipeline + web/Telegram-facing APIs."""

from __future__ import annotations

import logging
import logging.config
import uuid
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app import __version__
from app.config import get_settings
from app.data_loaders import (
    clear_data_caches,
    eligible_for_user,
    load_services,
    load_towns,
    verified_services,
)
from app.embeddings import HashingEmbedder
from app.events import log_event
from app.nearby import find_nearby, next_after_failure
from app.pipeline import Pipeline, handle_message
from app.portal import (
    build_insights,
    create_consent,
    create_handoff,
    delete_session,
    get_case,
    get_handoff_status,
    get_portal,
    list_audit,
    list_cases,
    revoke_consent,
    set_session_pref,
    staff_from_token,
    staff_login,
    update_case,
)
from app.retrieval import LawRetriever, find_services
from app.schemas import (
    CaseType,
    HealthResponse,
    MessageRequest,
    ServiceKind,
    WebMessageResponse,
)
from app.web_compat import normalize_inbound_option, service_to_web, to_web_message

logger = logging.getLogger(__name__)

_pipeline: Pipeline | None = None


class DropBodyFilter(logging.Filter):
    """Never log request bodies (location may travel only there)."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        lowered = msg.lower()
        if "latitude" in lowered or "longitude" in lowered or '"lat"' in lowered:
            record.msg = "[redacted body-like log line]"
            record.args = ()
        return True


def get_pipeline() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        settings = get_settings()
        _pipeline = Pipeline(
            settings=settings,
            prefer_hashing_embeddings=True,
            law_retriever=LawRetriever(
                embedder=HashingEmbedder(),
                settings=settings,
            ),
        )
        _pipeline.laws.build_index()
    return _pipeline


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
    for name in ("uvicorn.access", "uvicorn", "fastapi"):
        logging.getLogger(name).addFilter(DropBodyFilter())
    logging.getLogger("app").addFilter(DropBodyFilter())


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    settings = get_settings()
    logger.info(
        "starting yesua-demtse-ai version=%s models=%s",
        __version__,
        settings.model_ids(),
    )
    get_pipeline()
    yield


app = FastAPI(
    title="Yesua Demtse AI",
    description="AI integration layer for Her Voice (GBV support). Survivor endpoints need no auth.",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _bearer_staff(authorization: str | None) -> dict[str, Any] | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    return staff_from_token(token)


def _require_staff(authorization: str | None) -> dict[str, Any]:
    staff = _bearer_staff(authorization)
    if not staff:
        raise HTTPException(status_code=401, detail="staff auth required")
    return staff


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        models=settings.model_ids(),
    )


# ---------------------------------------------------------------------------
# Survivor: message (web-shaped response)
# ---------------------------------------------------------------------------


@app.post("/message")
def post_message(body: MessageRequest) -> dict[str, Any]:
    """Survivor message — no auth. Returns web client shape when channel=web."""
    session_id = body.session_id or str(uuid.uuid4())
    if body.delete_after_hours is not None:
        set_session_pref(session_id, delete_after_hours=body.delete_after_hours)

    option = normalize_inbound_option(body.option)
    payload = handle_message(
        session_id=session_id,
        text=body.text,
        channel=body.channel,
        language_setting=body.language_setting,
        option=option,
        region=body.region,
        pipeline=get_pipeline(),
    )
    if body.channel == "web":
        return to_web_message(payload).model_dump(mode="json")
    # Full pipeline payload for API / Telegram
    return payload.model_dump(mode="json")


# ---------------------------------------------------------------------------
# Survivor: rights (web RightsAnswer shape)
# ---------------------------------------------------------------------------


@app.get("/rights")
def get_rights(
    case_type: str | None = Query(default=None),
    language: str = Query(default="en"),
    q: str | None = Query(default=None),
    text: str | None = Query(default=None),
) -> dict[str, Any]:
    """Know-my-rights form. Query `text` is used for retrieval then discarded."""
    pipe = get_pipeline()
    lang = "am" if language == "am" else "en"
    types: list[CaseType] = []
    topic_map = {
        "sexual_violence": CaseType.SEXUAL_VIOLENCE,
        "domestic_violence": CaseType.DOMESTIC_VIOLENCE,
        "sextortion": CaseType.SEXTORTION,
        "other": CaseType.OTHER_GBV,
    }
    if case_type and case_type in topic_map:
        types = [topic_map[case_type]]
    elif case_type:
        try:
            types = [CaseType(case_type)]
        except ValueError:
            types = []

    query = (text or q or case_type or "rights").strip()
    facts = pipe.laws.retrieve_laws(
        query,
        types,
        k=3,
        min_score=0.01,
    )

    if not facts:
        log_event(event_kind="legal_gap", case_types=types or [CaseType.OTHER_GBV])
        return {
            "found": False,
            "is_crime": "",
            "rights": [],
            "next_steps": [
                "You can talk with a person who can help."
                if lang == "en"
                else "[VERIFY] ሊረዳዎት የሚችል ሰው ማነጋገር ይችላሉ።"
            ],
            "sources": [],
            "sample": True,
        }

    sources = []
    rights: list[str] = []
    next_steps: list[str] = []
    is_crime_parts: list[str] = []
    for fact in facts:
        body_text = fact.text_am if lang == "am" else fact.text_en
        rights.append(body_text)
        is_crime_parts.append(fact.title)
        sources.append(
            {
                "title": fact.source or fact.title,
                "article": fact.id,
                "date": str(fact.version_date),
            }
        )
        next_steps.append(
            "This is information, not legal advice."
            if lang == "en"
            else "[VERIFY] ይህ መረጃ ነው እንጂ ሕጋዊ ምክር አይደለም።"
        )

    return {
        "found": True,
        "is_crime": " / ".join(is_crime_parts),
        "rights": rights,
        "next_steps": list(dict.fromkeys(next_steps)),
        "sources": sources,
        "sample": any("VERIFY" in (f.title or "") or "VERIFY" in (f.source or "") for f in facts),
    }


# ---------------------------------------------------------------------------
# Survivor: shelters directory (web form) + referral failure
# ---------------------------------------------------------------------------


@app.get("/shelters")
def get_shelters(
    language: str = Query(default="en"),
    town: str | None = Query(default=None),
    need: str | None = Query(default=None),
) -> dict[str, Any]:
    """Verified directory for the Find shelter web form. Never returns shelter street addresses."""
    settings = get_settings()
    lang: Literal["am", "en"] = "am" if language == "am" else "en"
    services = verified_services(settings=settings)
    results: list[dict[str, Any]] = []
    for entry in services:
        if not eligible_for_user(entry, settings=settings):
            # Keep hotlines / recently verified; eligibility excludes closed + stale
            if entry.kind != ServiceKind.HOTLINE:
                continue
        view = service_to_web(entry, lang=lang)
        if view is None:
            continue
        if town and view["town"] != town:
            continue
        if need and need.lower() not in [n.lower() for n in entry.needs] + [
            c.lower() for c in entry.capabilities
        ]:
            if need.lower() != entry.kind.value:
                continue
        results.append(view)
    return {"results": results, "count": len(results)}


class ReferralFailureBody(BaseModel):
    region: str | None = None
    service_type: str | None = None
    reason: str | None = None
    language: Literal["am", "en"] = "en"
    entry_id: str | None = None
    # Nearby extension
    need: str | None = None
    town_id: str | None = None


@app.post("/referral-failure")
def post_referral_failure(body: ReferralFailureBody) -> dict[str, Any]:
    """Anonymous failed-referral report; returns next eligible directory entry."""
    settings = get_settings()
    lang: Literal["am", "en"] = body.language
    town_id = body.town_id or body.region
    need = body.need or "any"
    if body.service_type == "shelter":
        need = "shelter"
    elif body.service_type in {"health_facility", "one_stop_center"}:
        need = "medical"
    elif body.service_type == "police_gender_desk":
        need = "police"

    log_event(
        event_kind="referral_failed",
        region=town_id,
        extra={
            "service_kind": need,
            "town": town_id or "unknown",
            "reason": body.reason or "no_answer",
        },
    )

    failed_id = body.entry_id or ""
    nearby = next_after_failure(failed_id, town_id=town_id, need=need, settings=settings)
    if not nearby.items:
        # Fall back to web directory next option
        services = verified_services(settings=settings)
        for entry in services:
            if failed_id and entry.id == failed_id:
                continue
            if town_id and entry.town_id and entry.town_id != town_id:
                continue
            if entry.status.value == "full":
                continue
            view = service_to_web(entry, lang=lang)
            if view:
                return {"next": view}
        return {"next": None}

    # Map first nearby item back through ServiceEntry if possible
    services_by_id = {s.id: s for s in load_services(settings=settings)}
    first = nearby.items[0]
    entry = services_by_id.get(first.id)
    if entry:
        return {"next": service_to_web(entry, lang=lang)}
    return {"next": None}


# ---------------------------------------------------------------------------
# Nearby (POST body only — never GET with coordinates)
# ---------------------------------------------------------------------------


class NearbyLocation(BaseModel):
    lat: float
    lon: float


class NearbyRequest(BaseModel):
    session_id: str | None = None
    need: Literal["medical", "police", "legal", "shelter", "any"] = "any"
    location: NearbyLocation | None = None
    town_id: str | None = None
    case_types: list[str] = Field(default_factory=list)
    accepts_children: bool | None = None
    language: Literal["am", "en"] = "en"


@app.post("/nearby")
def post_nearby(body: NearbyRequest) -> dict[str, Any]:
    """Find help near me. Coordinates only in body; coarsened then discarded."""
    settings = get_settings()
    labels = {
        "en": {
            "distance_note": "Distance is approximate",
            "call_note": "Call before you go; hours can change",
        },
        "am": {
            "distance_note": "[VERIFY] ርቀቱ ግምታዊ ነው",
            "call_note": "[VERIFY] ከመሄድዎ በፊት ይደውሉ፤ ሰዓታት ሊቀየሩ ይችላሉ",
        },
    }
    notes = labels["am" if body.language == "am" else "en"]

    if body.location is None and not body.town_id:
        towns = [
            {
                "id": t.id,
                "name_en": t.name_en,
                "name_am": t.name_am,
                "region": t.region,
                "parent_id": t.parent_id,
            }
            for t in load_towns(settings=settings)
        ]
        return {"towns": towns, "items": [], "notes": notes}

    area: dict[str, Any]
    if body.location is not None:
        # Use once in memory — do not log.
        area = {"lat": body.location.lat, "lon": body.location.lon}
    else:
        area = {"town_id": body.town_id}

    result = find_nearby(
        area,
        need=body.need,
        case_types=body.case_types or None,
        accepts_children=body.accepts_children,
        settings=settings,
    )
    # body.location falls out of scope; never persisted
    hotlines = []
    if not result.items:
        for h in find_services(type="hotline", settings=settings):
            hotlines.append(h)

    return {
        **result.as_dict(),
        "notes": notes,
        "hotlines": hotlines if not result.items else [],
        "offer_human": not bool(result.items),
    }


@app.get("/towns")
def get_towns(language: str = Query(default="en")) -> dict[str, Any]:
    settings = get_settings()
    lang = "am" if language == "am" else "en"
    items = []
    for t in load_towns(settings=settings):
        items.append(
            {
                "id": t.id,
                "name": t.name_am if lang == "am" else t.name_en,
                "name_en": t.name_en,
                "name_am": t.name_am,
                "region": t.region,
                "parent_id": t.parent_id,
            }
        )
    return {"towns": items, "count": len(items)}


# ---------------------------------------------------------------------------
# Consent / handoff / session
# ---------------------------------------------------------------------------


class ConsentBody(BaseModel):
    session_id: str | None = None
    recipient_type: str = "legal_volunteer"
    fields_shared: list[str] = Field(default_factory=list)


class HandoffBody(BaseModel):
    session_id: str | None = None
    consent_id: str
    fields: dict[str, str] = Field(default_factory=dict)


class SessionDeleteBody(BaseModel):
    session_id: str


@app.post("/consent")
def post_consent(body: ConsentBody) -> dict[str, Any]:
    return create_consent(
        session_id=body.session_id,
        recipient_type=body.recipient_type,
        fields_shared=body.fields_shared,
    )


@app.post("/handoff")
def post_handoff(body: HandoffBody) -> dict[str, Any]:
    try:
        return create_handoff(
            session_id=body.session_id,
            consent_id=body.consent_id,
            fields=body.fields,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/handoff/{case_id}/status")
def handoff_status(case_id: str) -> dict[str, Any]:
    status = get_handoff_status(case_id)
    if status is None:
        raise HTTPException(status_code=404, detail="not found")
    return {"status": status}


@app.post("/consent/{consent_id}/revoke")
def consent_revoke(consent_id: str) -> dict[str, Any]:
    ok = revoke_consent(consent_id)
    if not ok:
        raise HTTPException(status_code=404, detail="not found")
    return {"revoked": True}


@app.post("/session/delete")
def session_delete(body: SessionDeleteBody) -> dict[str, Any]:
    delete_session(body.session_id)
    return {"deleted": True, "ours_only": True}


# ---------------------------------------------------------------------------
# Staff auth + cases + insights + audit + admin
# ---------------------------------------------------------------------------


class LoginBody(BaseModel):
    email: str
    password: str


class CasePatchBody(BaseModel):
    action: Literal["accept", "decline", "refer"]
    note: str = ""


@app.post("/auth/login")
def auth_login(body: LoginBody) -> dict[str, Any]:
    try:
        return staff_login(body.email, body.password)
    except RuntimeError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.get("/cases")
def cases_list(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _require_staff(authorization)
    return {"cases": list_cases()}


@app.get("/cases/{case_id}")
def cases_get(case_id: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    staff = _require_staff(authorization)
    case = get_case(case_id, actor=staff.get("name"))
    if case is None:
        raise HTTPException(status_code=404, detail="not found")
    return case


@app.patch("/cases/{case_id}")
def cases_patch(
    case_id: str,
    body: CasePatchBody,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    staff = _require_staff(authorization)
    case = update_case(case_id, body.action, body.note, actor=staff.get("name"))
    if case is None:
        raise HTTPException(status_code=404, detail="not found")
    return case


@app.get("/insights")
def insights(
    language: str = Query(default="en"),
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_staff(authorization)
    return build_insights(language=language)


@app.get("/audit-log")
def audit_log(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _require_staff(authorization)
    return {"entries": list_audit()}


@app.get("/admin/services")
def admin_services_get(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    staff = _require_staff(authorization)
    if staff.get("role") != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    portal = get_portal()
    if portal.admin_services:
        return list(portal.admin_services.values())
    # Seed view from directory file (read-only mirror until saved)
    out = []
    for entry in load_services():
        web = service_to_web(entry, lang="en")
        if not web:
            continue
        out.append(
            {
                "entry_id": entry.id,
                "name": entry.name_en,
                "type": web["type"],
                "town": entry.town_id or "addis_ababa",
                "phone": entry.phone or "",
                "hours": entry.hours_text or "",
                "serves": entry.serves or "",
                "status": web["status"],
                "verified": bool(entry.verified_by and entry.last_verified),
                "verified_by": entry.verified_by or "",
                "last_verified": str(entry.last_verified or ""),
            }
        )
    return out


@app.post("/admin/services")
@app.put("/admin/services")
async def admin_services_save(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    staff = _require_staff(authorization)
    if staff.get("role") != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    entry = await request.json()
    portal = get_portal()
    entry_id = entry.get("entry_id") or f"admin-{uuid.uuid4().hex[:8]}"
    entry["entry_id"] = entry_id
    portal.admin_services[entry_id] = entry
    clear_data_caches()
    return entry


@app.get("/admin/laws")
def admin_laws_get(authorization: str | None = Header(default=None)) -> list[dict[str, Any]]:
    staff = _require_staff(authorization)
    if staff.get("role") != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    portal = get_portal()
    if portal.admin_laws:
        return list(portal.admin_laws.values())
    pipe = get_pipeline()
    out = []
    for fact in pipe.laws.facts:
        out.append(
            {
                "entry_id": fact.id,
                "law_name": fact.title,
                "article": fact.id,
                "version_date": str(fact.version_date),
                "summary_en": fact.text_en,
                "summary_am": fact.text_am,
                "reviewed": bool(fact.verified_by),
                "reviewer": fact.verified_by or "",
                "review_date": str(fact.last_verified or ""),
            }
        )
    return out


@app.post("/admin/laws")
@app.put("/admin/laws")
async def admin_laws_save(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    staff = _require_staff(authorization)
    if staff.get("role") != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    entry = await request.json()
    portal = get_portal()
    entry_id = entry.get("entry_id") or f"law-{uuid.uuid4().hex[:8]}"
    entry["entry_id"] = entry_id
    portal.admin_laws[entry_id] = entry
    return entry
