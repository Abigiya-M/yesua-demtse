"""Load placeholder playbooks, laws, and services from data/."""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import Settings, get_settings
from app.schemas import CaseType, Fact, Playbook, PlaybookStep, ServiceEntry

logger = logging.getLogger(__name__)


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
    services = [ServiceEntry.model_validate(item) for item in (entries_raw or [])]
    logger.info("services_loaded count=%s", len(services))
    return services


def verified_services(services: list[ServiceEntry] | None = None, *, settings: Settings | None = None) -> list[ServiceEntry]:
    """Return only entries that have verified_by and last_verified."""
    items = services if services is not None else load_services(settings=settings)
    return [
        s
        for s in items
        if s.verified_by and s.last_verified
    ]


def public_service_view(entry: ServiceEntry) -> dict[str, Any]:
    """API-safe service dict — never includes shelter street addresses."""
    return {
        "id": entry.id,
        "name": entry.name,
        "type": entry.type,
        "town": entry.town,
        "phone": entry.phone,
        "intake_route": entry.intake_route,
        "needs": list(entry.needs),
        "verified_by": entry.verified_by,
        "last_verified": entry.last_verified,
        # address intentionally omitted
    }


@lru_cache(maxsize=1)
def cached_playbooks() -> dict[str, Playbook]:
    return load_playbooks()


@lru_cache(maxsize=1)
def cached_laws() -> tuple[Fact, ...]:
    return tuple(load_laws())


@lru_cache(maxsize=1)
def cached_services() -> tuple[ServiceEntry, ...]:
    return tuple(load_services())


def clear_data_caches() -> None:
    cached_playbooks.cache_clear()
    cached_laws.cache_clear()
    cached_services.cache_clear()
