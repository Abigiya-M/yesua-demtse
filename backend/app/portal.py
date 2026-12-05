"""In-memory consent, cases, audit, and insights for web staff/survivor wiring.

Synthetic / demo-safe only. Never stores chat message text.
Refuse to treat this as production persistence.
"""

from __future__ import annotations

import logging
import os
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from app.events import get_events
from app.schemas import DangerLevel

logger = logging.getLogger(__name__)

ConsentField = Literal["case_type", "region", "urgency", "contact_method", "help_wanted"]
CaseStatus = Literal["waiting", "accepted", "referred", "declined"]
CaseAction = Literal["accept", "decline", "refer"]
StaffRole = Literal["responder", "admin"]

MIN_GROUP = 5


class PortalStore:
    def __init__(self) -> None:
        self.consents: dict[str, dict[str, Any]] = {}
        self.cases: dict[str, dict[str, Any]] = {}
        self.audit: list[dict[str, Any]] = []
        self.sessions: dict[str, dict[str, Any]] = {}  # token -> staff
        self.admin_services: dict[str, dict[str, Any]] = {}
        self.admin_laws: dict[str, dict[str, Any]] = {}
        # session_id -> delete_after_hours preference (no message text)
        self.session_prefs: dict[str, dict[str, Any]] = {}

    def clear(self) -> None:
        self.__init__()


_STORE = PortalStore()


def get_portal() -> PortalStore:
    return _STORE


def reset_portal() -> None:
    _STORE.clear()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def set_session_pref(session_id: str, *, delete_after_hours: int | None = None) -> None:
    prefs = _STORE.session_prefs.setdefault(session_id, {})
    if delete_after_hours is not None:
        prefs["delete_after_hours"] = delete_after_hours


def delete_session(session_id: str) -> None:
    """Drop our copy of session state only — never claim her phone copy is erased."""
    from app.playbooks import get_default_store

    get_default_store().delete(session_id)
    _STORE.session_prefs.pop(session_id, None)
    logger.info("session_deleted_ours_only")


def create_consent(
    *,
    session_id: str | None,
    recipient_type: str,
    fields_shared: list[str],
) -> dict[str, Any]:
    # session_id is accepted for API compatibility but never stored on the consent record.
    _ = session_id
    consent_id = f"consent-{uuid.uuid4().hex[:12]}"
    record = {
        "consent_id": consent_id,
        "recipient_type": recipient_type,
        "fields_shared": [f for f in fields_shared if f],
        "given_at": _now(),
        "revoked": False,
    }
    _STORE.consents[consent_id] = record
    return {
        "consent_id": consent_id,
        "given_at": record["given_at"],
        "fields_shared": record["fields_shared"],
    }


def revoke_consent(consent_id: str) -> bool:
    rec = _STORE.consents.get(consent_id)
    if not rec:
        return False
    rec["revoked"] = True
    # Mark linked cases as declined for staff queue clarity.
    for case in _STORE.cases.values():
        if case.get("consent", {}).get("consent_id") == consent_id:
            case["status"] = "declined"
            case["activity"].append({"at": _now(), "action": "declined", "note": "consent_revoked"})
            _audit(None, "consent_revoked", case["case_id"])
    _audit(None, "consent_revoked", "")
    return True


def create_handoff(
    *,
    session_id: str | None,
    consent_id: str,
    fields: dict[str, str],
    level: str = "medium",
) -> dict[str, Any]:
    consent = _STORE.consents.get(consent_id)
    if not consent or consent.get("revoked"):
        raise ValueError("invalid_consent")
    case_id = f"case-{uuid.uuid4().hex[:12]}"
    shared = {k: v for k, v in fields.items() if k in consent["fields_shared"] and v}
    case = {
        "case_id": case_id,
        "level": level if level in {"low", "medium", "high"} else "medium",
        "status": "waiting",
        "created_at": _now(),
        "shared": shared,
        "consent": {
            "consent_id": consent_id,
            "given_at": consent["given_at"],
            "fields_shared": list(consent["fields_shared"]),
        },
        "activity": [{"at": _now(), "action": "consent_given"}],
    }
    _STORE.cases[case_id] = case
    _audit(None, "consent_given", case_id)
    # session_id intentionally unused beyond optional pref cleanup — not stored on case
    _ = session_id
    return {"consent_id": consent_id, "case_id": case_id, "status": "sent"}


def get_handoff_status(case_id: str) -> str | None:
    case = _STORE.cases.get(case_id)
    if not case:
        return None
    status = case["status"]
    mapping = {"waiting": "sent", "accepted": "accepted", "declined": "declined", "referred": "referred"}
    return mapping.get(status, "sent")


def list_cases() -> list[dict[str, Any]]:
    return sorted(_STORE.cases.values(), key=lambda c: c["created_at"], reverse=True)


def get_case(case_id: str, *, actor: str | None = None) -> dict[str, Any] | None:
    case = _STORE.cases.get(case_id)
    if not case:
        return None
    case = dict(case)
    case["activity"] = list(case.get("activity") or [])
    case["activity"].append({"at": _now(), "action": "viewed"})
    _STORE.cases[case_id]["activity"] = case["activity"]
    _audit(actor, "viewed", case_id)
    return case


def update_case(case_id: str, action: CaseAction, note: str = "", *, actor: str | None = None) -> dict[str, Any] | None:
    case = _STORE.cases.get(case_id)
    if not case:
        return None
    status_map = {"accept": "accepted", "decline": "declined", "refer": "referred"}
    case["status"] = status_map[action]
    case["activity"].append({"at": _now(), "action": status_map[action], "note": note or None})
    _audit(actor, status_map[action], case_id)
    return case


def _audit(actor: str | None, action: str, case_id: str) -> None:
    _STORE.audit.append(
        {
            "log_id": f"log-{uuid.uuid4().hex[:10]}",
            "at": _now(),
            "actor": actor,
            "action": action,
            "case_id": case_id,
        }
    )


def list_audit() -> list[dict[str, Any]]:
    return list(reversed(_STORE.audit))


def staff_login(email: str, password: str) -> dict[str, Any]:
    """Demo staff login. VERIFY: replace with real auth before production."""
    if os.getenv("ENV", "").lower() == "production":
        raise RuntimeError("demo staff login disabled in production")
    _ = password  # not logged
    token = secrets.token_urlsafe(24)
    role: StaffRole = "admin" if "admin" in (email or "").lower() else "responder"
    name = (email or "staff").split("@")[0] or "staff"
    _STORE.sessions[token] = {"token": token, "name": name, "role": role, "email": email}
    return {"token": token, "name": name, "role": role}


def staff_from_token(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    return _STORE.sessions.get(token)


def build_insights(language: str = "en") -> dict[str, Any]:
    """Aggregate anonymous events with min-group suppression."""
    events = get_events()
    by_region_type: dict[tuple[str, str], int] = {}
    referral_gaps: dict[tuple[str, str, str], int] = {}
    legal_gaps: dict[str, int] = {}
    failed_by_region: dict[str, dict[str, int]] = {}

    for ev in events:
        region = str(ev.get("region") or "addis_ababa")
        if region not in {"addis_ababa", "oromia", "amhara", "sidama", "tigray"}:
            # Map town ids into insight regions
            if region in {"adama"}:
                region = "oromia"
            elif region.startswith("addis"):
                region = "addis_ababa"
            else:
                region = "addis_ababa"
        types = ev.get("case_types") or ["other"]
        for t in types:
            t_s = str(t)
            if t_s not in {"domestic_violence", "sexual_violence", "sextortion"}:
                t_s = "other"
            key = (region, t_s)
            by_region_type[key] = by_region_type.get(key, 0) + 1
        kind = ev.get("event_kind")
        if kind in {"no_verified_service", "referral_failed"}:
            st = str(ev.get("service_kind") or ev.get("need") or "shelter")
            # Map to web ServiceType-ish
            web_st = {
                "medical": "health_facility",
                "police": "police_gender_desk",
                "legal": "one_stop_center",
                "shelter": "shelter",
                "any": "shelter",
            }.get(st, st if st in {"shelter", "one_stop_center", "police_gender_desk", "health_facility", "hotline"} else "shelter")
            reason = str(ev.get("reason") or "no_answer")
            if reason not in {"full", "closed", "no_answer", "too_far"}:
                reason = "no_answer"
            gkey = (region, web_st, reason)
            referral_gaps[gkey] = referral_gaps.get(gkey, 0) + 1
            bucket = failed_by_region.setdefault(region, {"referrals": 0, "failed": 0})
            bucket["failed"] += 1
            bucket["referrals"] += 1
        if kind == "legal_gap":
            legal_gaps["legal_gap"] = legal_gaps.get("legal_gap", 0) + 1
        if ev.get("referral_shelter") or ev.get("referral_human"):
            bucket = failed_by_region.setdefault(region, {"referrals": 0, "failed": 0})
            bucket["referrals"] += 1

    def keep(n: int) -> bool:
        return n >= MIN_GROUP

    note = (
        "[VERIFY] No clear provision flagged in verified sources"
        if language == "en"
        else "[VERIFY] በተረጋገጡ ምንጮች ውስጥ ግልጽ ድንጋጌ አልተገኘም"
    )

    return {
        "synthetic": True,
        "min_group": MIN_GROUP,
        "kpis": {
            "cases": len(_STORE.cases),
            "median_minutes_to_referral": 0,
            "failed_referral_share": 0.0,
        },
        "by_region_type": [
            {"region": r, "case_type": t, "count": c}
            for (r, t), c in by_region_type.items()
            if keep(c)
        ],
        "failed_by_region": [
            {"region": r, "referrals": v["referrals"], "failed": v["failed"]}
            for r, v in failed_by_region.items()
            if keep(v["failed"]) and keep(v["referrals"])
        ],
        "referral_gaps": [
            {"region": r, "service_type": st, "reason": reason, "count": c}
            for (r, st, reason), c in referral_gaps.items()
            if keep(c)
        ],
        "legal_gap_flags": [
            {"flag_id": fid, "note": note, "count": c}
            for fid, c in legal_gaps.items()
            if keep(c)
        ],
    }


# Silence unused DangerLevel import warning by referencing
_ = DangerLevel
