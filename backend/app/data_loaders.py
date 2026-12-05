"""Load placeholder playbooks, laws, services, and towns from data/."""

from __future__ import annotations

import json
import logging
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings
from app.schemas import (
    SHELTER_FORBIDDEN_LOCATION_FIELDS,
    CaseType,
    Fact,
    Playbook,
    PlaybookStep,
    ServiceEntry,
    ServiceKind,
    ServiceStatus,
    TownEntry,
)

logger = logging.getLogger(__name__)


class ServiceDataValidationError(ValueError):
    """Raised when a directory entry violates hard design rules."""


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_playbook_file(path: Path) -> Playbook:
    raw = _read_json(path)
    steps = [PlaybookStep.model_validate(s) for s in (raw.get("steps") or [])]
    return Playbook(
        id=str(raw["id"]),
        title=str(raw.get("title") or raw["id"]),
        case_types=[CaseType(t) for t in (raw.get("case_types") or [])],
        steps=steps,
        reviewed_by=raw.get("reviewed_by"),
    )


def load_playbooks(
    directory: Path | None = None,
    *,
    settings: Settings | None = None,
) -> dict[str, Playbook]:
    cfg = settings or get_settings()
    root = directory or cfg.resolve_path(cfg.playbooks_directory)
    playbooks: dict[str, Playbook] = {}
    if not root.exists():
        logger.warning("playbooks_dir_missing path=%s", root)
        return playbooks
    for path in sorted(root.glob("*.json")):
        pb = load_playbook_file(path)
        playbooks[pb.id] = pb
        logger.info("playbook_loaded id=%s steps=%s", pb.id, len(pb.steps))
    return playbooks


def load_law_file(path: Path) -> Fact:
    raw = _read_json(path)
    return Fact.model_validate(raw)


def load_laws(
    glob_pattern: str | None = None,
    *,
    settings: Settings | None = None,
) -> list[Fact]:
    cfg = settings or get_settings()
    pattern = glob_pattern or cfg.retrieval.laws_glob
    paths = sorted(cfg.root_dir.glob(pattern))
    laws: list[Fact] = []
    for path in paths:
        fact = load_law_file(path)
        if fact.kind != "law":
            # Allow files that omit kind by defaulting in schema consumers.
            fact = fact.model_copy(update={"kind": fact.kind or "law"})
        laws.append(fact)
        logger.info("law_loaded id=%s", fact.id)
    return laws


def _raw_kind(item: dict[str, Any]) -> str | None:
    value = item.get("kind", item.get("type"))
    return str(value).lower() if value is not None else None


def validate_service_raw(item: dict[str, Any]) -> ServiceEntry:
    """Validate one raw service dict. Rejects shelters with any location field."""
    kind = _raw_kind(item)
    if kind == ServiceKind.SHELTER.value:
        forbidden_present = [
            key
            for key in SHELTER_FORBIDDEN_LOCATION_FIELDS
            if item.get(key) not in (None, "", [], {})
        ]
        if forbidden_present:
            raise ServiceDataValidationError(
                f"shelter entry {item.get('id')!r} must not include location fields: "
                + ", ".join(sorted(forbidden_present))
            )
    try:
        return ServiceEntry.model_validate(item)
    except ValidationError as exc:
        raise ServiceDataValidationError(
            f"invalid service entry {item.get('id')!r}: {exc}"
        ) from exc


def load_services(
    path: Path | None = None,
    *,
    settings: Settings | None = None,
) -> list[ServiceEntry]:
    cfg = settings or get_settings()
    services_path = path or cfg.resolve_path(cfg.services_path)
    if not services_path.exists():
        logger.warning("services_missing path=%s", services_path)
        return []
    raw = _read_json(services_path)
    entries_raw = raw.get("services") if isinstance(raw, dict) else raw
    services: list[ServiceEntry] = []
    for item in entries_raw or []:
        if not isinstance(item, dict):
            raise ServiceDataValidationError("service entry must be an object")
        services.append(validate_service_raw(item))
    logger.info("services_loaded count=%s", len(services))
    return services


def load_towns(
    path: Path | None = None,
    *,
    settings: Settings | None = None,
) -> list[TownEntry]:
    cfg = settings or get_settings()
    towns_path = path or cfg.resolve_path(cfg.towns_path)
    if not towns_path.exists():
        logger.warning("towns_missing path=%s", towns_path)
        return []
    raw = _read_json(towns_path)
    entries_raw = raw.get("towns") if isinstance(raw, dict) else raw
    towns = [TownEntry.model_validate(item) for item in (entries_raw or [])]
    logger.info("towns_loaded count=%s", len(towns))
    return towns


def _parse_verified_date(value: date | str | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def is_verification_fresh(
    entry: ServiceEntry,
    *,
    max_age_days: int | None = None,
    settings: Settings | None = None,
    today: date | None = None,
) -> bool:
    """True when verified_by + last_verified exist and last_verified is not stale."""
    cfg = settings or get_settings()
    age_limit = max_age_days if max_age_days is not None else cfg.nearby.max_age_days
    if not entry.verified_by or not entry.last_verified:
        return False
    verified_on = _parse_verified_date(entry.last_verified)
    if verified_on is None:
        return False
    as_of = today or datetime.now(timezone.utc).date()
    return (as_of - verified_on).days <= age_limit


def verified_services(
    services: list[ServiceEntry] | None = None,
    *,
    settings: Settings | None = None,
    require_fresh: bool = False,
    max_age_days: int | None = None,
    today: date | None = None,
) -> list[ServiceEntry]:
    """Return entries that have verified_by and last_verified.

    When require_fresh=True, also apply max_age_days (used by nearby eligibility).
    """
    items = services if services is not None else load_services(settings=settings)
    out: list[ServiceEntry] = []
    for s in items:
        if not (s.verified_by and s.last_verified):
            continue
        if require_fresh and not is_verification_fresh(
            s, max_age_days=max_age_days, settings=settings, today=today
        ):
            continue
        out.append(s)
    return out


def eligible_for_user(
    entry: ServiceEntry,
    *,
    settings: Settings | None = None,
    today: date | None = None,
) -> bool:
    """Entries returned to a user must be verified, fresh, and not closed."""
    if entry.status == ServiceStatus.CLOSED:
        return False
    return is_verification_fresh(entry, settings=settings, today=today)


def public_service_view(entry: ServiceEntry) -> dict[str, Any]:
    """API-safe service dict — never includes shelter street addresses or coordinates."""
    view: dict[str, Any] = {
        "id": entry.id,
        "kind": entry.kind.value,
        "type": entry.kind.value,
        "name": entry.name_en,
        "name_en": entry.name_en,
        "name_am": entry.name_am,
        "town": entry.town,
        "region": entry.region,
        "phone": entry.phone,
        "phone_note": entry.phone_note,
        "hours_text": entry.hours_text,
        "status": entry.status.value,
        "serves": entry.serves,
        "languages": list(entry.languages),
        "capabilities": list(entry.capabilities),
        "intake_route": entry.intake_route,
        "needs": list(entry.needs),
        "verified_by": entry.verified_by,
        "last_verified": (
            str(entry.last_verified) if entry.last_verified is not None else None
        ),
    }
    # Public places may expose address_text only (never for shelters).
    if entry.kind != ServiceKind.SHELTER and entry.address_text:
        view["address_text"] = entry.address_text
    # Coordinates are for ranking / map links only — not in the generic public list.
    return view


@lru_cache(maxsize=1)
def cached_playbooks() -> dict[str, Playbook]:
    return load_playbooks()


@lru_cache(maxsize=1)
def cached_laws() -> tuple[Fact, ...]:
    return tuple(load_laws())


@lru_cache(maxsize=1)
def cached_services() -> tuple[ServiceEntry, ...]:
    return tuple(load_services())


@lru_cache(maxsize=1)
def cached_towns() -> tuple[TownEntry, ...]:
    return tuple(load_towns())


def clear_data_caches() -> None:
    cached_playbooks.cache_clear()
    cached_laws.cache_clear()
    cached_services.cache_clear()
    cached_towns.cache_clear()
