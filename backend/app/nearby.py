"""Find help near me — verified directory ranking (no user location stored)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal, Sequence

from app.config import Settings, get_settings
from app.data_loaders import eligible_for_user, load_services, load_towns
from app.events import log_event
from app.geo import band, coarsen, format_distance_band_am, format_distance_band_en, haversine_km, map_link, valid_in_country
from app.schemas import CaseType, ServiceEntry, ServiceKind, ServiceStatus, TownEntry

logger = logging.getLogger(__name__)

Need = Literal["medical", "police", "legal", "shelter", "any"]

NEED_KINDS: dict[str, frozenset[ServiceKind]] = {
    "medical": frozenset(
        {ServiceKind.HOSPITAL, ServiceKind.HEALTH_CENTER, ServiceKind.ONE_STOP_CENTER}
    ),
    "police": frozenset({ServiceKind.POLICE_STATION, ServiceKind.GENDER_DESK}),
    "legal": frozenset({ServiceKind.LEGAL_AID}),
    "shelter": frozenset({ServiceKind.SHELTER}),
    "any": frozenset(
        {
            ServiceKind.HOSPITAL,
            ServiceKind.HEALTH_CENTER,
            ServiceKind.ONE_STOP_CENTER,
            ServiceKind.POLICE_STATION,
            ServiceKind.GENDER_DESK,
            ServiceKind.LEGAL_AID,
            ServiceKind.SHELTER,
        }
    ),
}


@dataclass
class NearbyItem:
    id: str
    kind: str
    name_en: str
    name_am: str
    phone: str | None
    hours_text: str | None
    serves: str | None
    status: str
    last_verified: str | None
    verified_by: str | None
    town: str | None
    town_id: str | None
    intake_route: str | None = None
    distance_band: str | None = None
    distance_band_en: str | None = None
    distance_band_am: str | None = None
    map_link: str | None = None
    may_be_full: bool = False
    sources: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "name_en": self.name_en,
            "name_am": self.name_am,
            "phone": self.phone,
            "hours_text": self.hours_text,
            "serves": self.serves,
            "status": self.status,
            "last_verified": self.last_verified,
            "verified_by": self.verified_by,
            "town": self.town,
            "town_id": self.town_id,
            "intake_route": self.intake_route,
            "distance_band": self.distance_band,
            "distance_band_en": self.distance_band_en,
            "distance_band_am": self.distance_band_am,
            "map_link": self.map_link,
            "may_be_full": self.may_be_full,
            "sources": list(self.sources),
        }


@dataclass
class NearbyResult:
    items: list[NearbyItem]
    reason: str | None = None
    town_id: str | None = None
    need: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "items": [i.as_dict() for i in self.items],
            "count": len(self.items),
            "reason": self.reason,
            "town_id": self.town_id,
            "need": self.need,
        }


def _town_match(entry: ServiceEntry, town_id: str | None, town_label: str | None) -> bool:
    if town_id and entry.town_id:
        return entry.town_id == town_id
    if town_label and entry.town:
        return town_label.lower() in entry.town.lower()
    if town_id and entry.town:
        # Fallback: town_id token appears in town label
        return town_id.replace("_", " ") in entry.town.lower()
    return True


def _status_sort_key(status: ServiceStatus) -> int:
    if status == ServiceStatus.OPEN:
        return 0
    if status == ServiceStatus.UNKNOWN:
        return 1
    if status == ServiceStatus.FULL:
        return 2
    return 3


def _to_item(
    entry: ServiceEntry,
    *,
    distance_km: float | None,
    settings: Settings,
) -> NearbyItem:
    is_shelter = entry.kind == ServiceKind.SHELTER
    band_key = None
    band_en = None
    band_am = None
    link = None
    if not is_shelter and distance_km is not None:
        band_key = band(distance_km, settings.nearby.distance_band_step_km)
        band_en = format_distance_band_en(band_key)
        band_am = format_distance_band_am(band_key)
        link = map_link(entry, settings=settings)
    return NearbyItem(
        id=entry.id,
        kind=entry.kind.value,
        name_en=entry.name_en,
        name_am=entry.name_am,
        phone=entry.phone,
        hours_text=entry.hours_text,
        serves=entry.serves,
        status=entry.status.value,
        last_verified=str(entry.last_verified) if entry.last_verified else None,
        verified_by=entry.verified_by,
        town=entry.town,
        town_id=entry.town_id,
        intake_route=entry.intake_route if is_shelter or entry.kind == ServiceKind.HOTLINE else entry.intake_route,
        distance_band=band_key,
        distance_band_en=band_en,
        distance_band_am=band_am,
        map_link=link,
        may_be_full=entry.status == ServiceStatus.FULL,
        sources=["verified_directory"],
    )


def _resolve_area(
    area: dict[str, Any],
    *,
    settings: Settings,
    towns: Sequence[TownEntry],
) -> tuple[float, float, str | None, str | None] | None:
    """Return (coarse_lat, coarse_lon, town_id, town_label) or None if invalid."""
    if "town_id" in area and area.get("town_id"):
        town_id = str(area["town_id"])
        match = next((t for t in towns if t.id == town_id), None)
        if match is None:
            return None
        clat, clon = coarsen(match.latitude, match.longitude, settings=settings)
        return clat, clon, match.id, match.name_en

    if "lat" in area and "lon" in area:
        try:
            lat = float(area["lat"])
            lon = float(area["lon"])
        except (TypeError, ValueError):
            return None
        if not valid_in_country(lat, lon, settings=settings):
            return None
        clat, clon = coarsen(lat, lon, settings=settings)
        # Infer nearest town for shelter listing / gap events (coarse centroid only).
        nearest_id = None
        nearest_label = None
        if towns:
            best = None
            for t in towns:
                d = haversine_km((clat, clon), (t.latitude, t.longitude))
                if best is None or d < best[0]:
                    best = (d, t)
            if best is not None:
                nearest_id = best[1].id
                nearest_label = best[1].name_en
        return clat, clon, nearest_id, nearest_label
    return None


def find_nearby(
    area: dict[str, Any],
    need: Need | str = "any",
    k: int | None = None,
    max_radius_km: float | None = None,
    *,
    case_types: Sequence[CaseType | str] | None = None,
    accepts_children: bool | None = None,
    services: list[ServiceEntry] | None = None,
    towns: list[TownEntry] | None = None,
    settings: Settings | None = None,
    today: date | None = None,
    log_gaps: bool = True,
) -> NearbyResult:
    """Rank verified nearby help. Coarsens area lat/lon first; never logs coordinates."""
    cfg = settings or get_settings()
    pool = services if services is not None else load_services(settings=cfg)
    town_list = towns if towns is not None else load_towns(settings=cfg)
    top_k = k if k is not None else cfg.nearby.default_k
    radius = max_radius_km if max_radius_km is not None else cfg.nearby.max_radius_km
    need_key = str(need).lower()
    kinds = NEED_KINDS.get(need_key, NEED_KINDS["any"])

    resolved = _resolve_area(area, settings=cfg, towns=town_list)
    if resolved is None:
        return NearbyResult(items=[], reason="bad_coordinates", need=need_key)

    clat, clon, town_id, town_label = resolved
    # Raw area values must not be used after coarsening.
    del area

    require_post_assault = False
    if need_key == "medical" and case_types:
        normalized = {
            (t.value if isinstance(t, CaseType) else str(t)) for t in case_types
        }
        if CaseType.SEXUAL_VIOLENCE.value in normalized:
            require_post_assault = True

    eligible: list[ServiceEntry] = []
    for entry in pool:
        if entry.kind not in kinds:
            continue
        if entry.kind == ServiceKind.HOTLINE:
            continue
        if not eligible_for_user(entry, settings=cfg, today=today):
            continue
        if require_post_assault and "post_assault_care" not in [
            c.lower() for c in entry.capabilities
        ]:
            continue
        if need_key == "shelter":
            if not _town_match(entry, town_id, town_label):
                continue
            if accepts_children is True and "accepts_children" not in [
                c.lower() for c in entry.capabilities
            ]:
                continue
        eligible.append(entry)

    items: list[NearbyItem] = []

    if need_key == "shelter":
        # Shelters: by town only — never distance, never map link.
        shelter_pool = sorted(
            eligible,
            key=lambda e: (_status_sort_key(e.status), e.name_en),
        )
        for entry in shelter_pool[:top_k]:
            items.append(_to_item(entry, distance_km=None, settings=cfg))
    else:
        # Public places: rank by distance; exclude shelters from distance ranking mix
        # when need is specific; for "any", shelters are town-listed without distance.
        public = [e for e in eligible if e.kind != ServiceKind.SHELTER]
        shelters = [e for e in eligible if e.kind == ServiceKind.SHELTER]

        scored: list[tuple[float, ServiceEntry]] = []
        unscored: list[ServiceEntry] = []
        for entry in public:
            if entry.has_coordinates():
                d = haversine_km((clat, clon), (float(entry.latitude), float(entry.longitude)))
                scored.append((d, entry))
            else:
                unscored.append(entry)

        within = [(d, e) for d, e in scored if d <= radius]
        if not within:
            # Expand once to town-level (all scored in town / all scored).
            if town_id:
                within = [
                    (d, e)
                    for d, e in scored
                    if _town_match(e, town_id, town_label)
                ]
            if not within:
                within = scored

        within.sort(key=lambda pair: (_status_sort_key(pair[1].status), pair[0]))
        for d, entry in within[:top_k]:
            items.append(_to_item(entry, distance_km=d, settings=cfg))

        # Fill with town-listed public places lacking coordinates.
        if len(items) < top_k:
            for entry in sorted(unscored, key=lambda e: (_status_sort_key(e.status), e.name_en)):
                if not _town_match(entry, town_id, town_label):
                    continue
                items.append(_to_item(entry, distance_km=None, settings=cfg))
                if len(items) >= top_k:
                    break

        if need_key == "any" and len(items) < top_k:
            for entry in sorted(
                shelters, key=lambda e: (_status_sort_key(e.status), e.name_en)
            ):
                if not _town_match(entry, town_id, town_label):
                    continue
                items.append(_to_item(entry, distance_km=None, settings=cfg))
                if len(items) >= top_k:
                    break

    if not items:
        reason = "no_verified_service"
        if log_gaps:
            log_event(
                event_kind="no_verified_service",
                region=town_id,
                extra={
                    "service_kind": need_key,
                    "town": town_id or "unknown",
                    # result_count bucket only — never coordinates
                    "result_count_bucket": "0",
                },
            )
            logger.info(
                "no_verified_service need=%s town=%s",
                need_key,
                town_id or "-",
            )
        return NearbyResult(items=[], reason=reason, town_id=town_id, need=need_key)

    log_event(
        event_kind="nearby_search",
        region=town_id,
        extra={
            "need": need_key,
            "town": town_id or "unknown",
            "result_count_bucket": _count_bucket(len(items)),
        },
    )
    return NearbyResult(items=items, reason=None, town_id=town_id, need=need_key)


def _count_bucket(n: int) -> str:
    if n <= 0:
        return "0"
    if n == 1:
        return "1"
    if n <= 3:
        return "2-3"
    return "4+"


def next_after_failure(
    failed_id: str,
    *,
    town_id: str | None,
    need: Need | str = "any",
    exclude_ids: Sequence[str] | None = None,
    settings: Settings | None = None,
) -> NearbyResult:
    """Return the next nearest eligible entry after a referral failure."""
    cfg = settings or get_settings()
    excluded = set(exclude_ids or [])
    excluded.add(failed_id)
    area = {"town_id": town_id} if town_id else {"town_id": "addis_ababa"}
    result = find_nearby(area, need=need, k=cfg.nearby.default_k + len(excluded), settings=cfg, log_gaps=False)
    filtered = [i for i in result.items if i.id not in excluded]
    if not filtered:
        log_event(
            event_kind="referral_failed",
            region=town_id,
            extra={"service_kind": need, "town": town_id or "unknown", "result_count_bucket": "0"},
        )
        return NearbyResult(items=[], reason="no_verified_service", town_id=town_id, need=str(need))
    log_event(
        event_kind="referral_failed",
        region=town_id,
        extra={"service_kind": need, "town": town_id or "unknown", "result_count_bucket": _count_bucket(len(filtered))},
    )
    return NearbyResult(items=filtered[: cfg.nearby.default_k], town_id=town_id, need=str(need))
