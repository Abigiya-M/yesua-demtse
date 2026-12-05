"""Anonymous event logging — never store message text or person identifiers."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from app.schemas import AnonymousEvent, CaseType, DangerLevel

logger = logging.getLogger("app.events")

# In-memory ring for tests; production can swap for a sink that still never stores text.
_EVENT_LOG: list[dict[str, Any]] = []


def clear_events() -> None:
    _EVENT_LOG.clear()


def get_events() -> list[dict[str, Any]]:
    return list(_EVENT_LOG)


def log_event(
    *,
    event_kind: str = "message",
    region: str | None = None,
    case_types: list[CaseType] | list[str] | None = None,
    level: DangerLevel | str | None = None,
    referral_human: bool = False,
    referral_shelter: bool = False,
    extra: dict[str, Any] | None = None,
) -> AnonymousEvent:
    """Log only aggregate/anonymous fields. Rejects any accidental text keys."""
    types: list[CaseType] = []
    for t in case_types or []:
        types.append(t if isinstance(t, CaseType) else CaseType(str(t)))

    level_e: DangerLevel | None = None
    if level is not None:
        level_e = level if isinstance(level, DangerLevel) else DangerLevel(str(level))

    # Strip forbidden keys if a caller passes extras.
    safe_extra: dict[str, Any] = {}
    if extra:
        banned = {"text", "message", "prompt", "reply", "session_id", "name", "phone", "email"}
        for key, value in extra.items():
            if key.lower() in banned:
                logger.warning("event_dropped_forbidden_key key=%s", key)
                continue
            safe_extra[key] = value

    event = AnonymousEvent(
        timestamp=datetime.now(timezone.utc),
        region=region,
        case_types=types,
        level=level_e,
        referral_human=referral_human,
        referral_shelter=referral_shelter,
        event_kind=event_kind,
    )
    payload = event.model_dump(mode="json")
    payload.update(safe_extra)
    _EVENT_LOG.append(payload)
    logger.info(
        "anon_event kind=%s level=%s types=%s human=%s shelter=%s region=%s",
        event_kind,
        level_e.value if level_e else "-",
        ",".join(t.value for t in types) or "-",
        referral_human,
        referral_shelter,
        region or "-",
    )
    return event
