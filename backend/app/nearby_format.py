"""Shared formatting for nearby / find-help replies (API + Telegram)."""

from __future__ import annotations

from typing import Any, Literal

from app.config import Settings, get_settings
from app.nearby import NearbyItem, NearbyResult, find_nearby
from app.retrieval import find_services

FIND_HELP_OPTION = {
    "id": "find_help",
    "label_en": "Find help near me",
    "label_am": "[VERIFY] አቅራቢያ እርዳታ ፈልጊ",
}

SHOW_NEARBY_OPTION = {
    "id": "show_nearby",
    "label_en": "Show places near me",
    "label_am": "[VERIFY] አቅራቢያ ያሉ ቦታዎችን አሳይ",
}

# VERIFY: honest note — Telegram keeps the location message on her phone until she deletes it.
LOCATION_HONEST_NOTE_EN = (
    "If you share your location, that message stays in your Telegram chat on your phone "
    "until you delete it there. We do not keep a copy of your location."
)
LOCATION_HONEST_NOTE_AM = (
    "[VERIFY] ቦታዎን ካጋሩ፣ ያ መልእክት በስልክዎ ቴሌግራም ውስጥ ይቀራል እስኪሰርዙት ድረስ። "
    "እኛ የቦታዎ ቅጂ አንይዝም።"
)

DISTANCE_NOTE_EN = "Distance is approximate"
DISTANCE_NOTE_AM = "[VERIFY] ርቀቱ ግምታዊ ነው"
CALL_NOTE_EN = "Call before you go; hours can change"
CALL_NOTE_AM = "[VERIFY] ከመሄድዎ በፊት ይደውሉ፤ ሰዓታት ሊቀየሩ ይችላሉ"


def with_find_help(options: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Append find_help once without reordering existing options."""
    opts = list(options or [])
    if any(isinstance(o, dict) and o.get("id") == "find_help" for o in opts):
        return opts
    opts.append(dict(FIND_HELP_OPTION))
    return opts


def hotline_lines(language: str, settings: Settings | None = None) -> list[str]:
    cfg = settings or get_settings()
    hotlines = find_services(type="hotline", settings=cfg)
    header = (
        "Emergency / hotline numbers:"
        if language != "am"
        else "[VERIFY] የአደጋ ጊዜ / ሆትላይን ቁጥሮች:"
    )
    lines = [header]
    for svc in hotlines:
        lines.append(f"- {svc.get('name')}: {svc.get('phone') or svc.get('intake_route')}")
    if len(lines) == 1:
        lines.append("[VERIFY] Numbers pending verification.")
    return lines


def format_nearby_item(item: NearbyItem, language: Literal["am", "en"] = "en") -> str:
    name = item.name_am if language == "am" else item.name_en
    lines = [
        f"• {name} ({item.kind})",
        f"  phone: {item.phone or '—'}",
    ]
    if item.hours_text:
        lines.append(f"  hours: {item.hours_text}")
    lines.append(f"  status: {item.status}" + (" (may be full)" if item.may_be_full else ""))
    if item.kind == "shelter":
        if item.intake_route:
            lines.append(f"  intake: {item.intake_route}")
    else:
        band = item.distance_band_am if language == "am" else item.distance_band_en
        if band:
            lines.append(f"  distance: {band}")
        if item.map_link:
            lines.append(f"  map: {item.map_link}")
    if item.last_verified:
        lines.append(f"  last verified: {item.last_verified}")
    return "\n".join(lines)


def format_nearby_result(
    result: NearbyResult,
    language: Literal["am", "en"] = "en",
    *,
    settings: Settings | None = None,
) -> str:
    cfg = settings or get_settings()
    notes = (
        f"{DISTANCE_NOTE_AM}\n{CALL_NOTE_AM}"
        if language == "am"
        else f"{DISTANCE_NOTE_EN}\n{CALL_NOTE_EN}"
    )
    if not result.items:
        offer = (
            "You can talk with a person who can help."
            if language != "am"
            else "[VERIFY] ሊረዳዎት የሚችል ሰው ማነጋገር ይችላሉ።"
        )
        return "\n".join(hotline_lines(language, cfg) + ["", offer, "", notes])

    parts = [format_nearby_item(i, language) for i in result.items]
    return "\n\n".join(parts) + f"\n\n{notes}"


def nearby_for_town(
    town_id: str,
    need: str = "any",
    *,
    language: Literal["am", "en"] = "en",
    case_types: list[Any] | None = None,
    settings: Settings | None = None,
) -> tuple[NearbyResult, str]:
    result = find_nearby(
        {"town_id": town_id},
        need=need,
        case_types=case_types,
        settings=settings,
    )
    return result, format_nearby_result(result, language, settings=settings)


def nearby_for_coords(
    lat: float,
    lon: float,
    need: str = "any",
    *,
    language: Literal["am", "en"] = "en",
    case_types: list[Any] | None = None,
    settings: Settings | None = None,
) -> tuple[NearbyResult, str]:
    """Caller must discard lat/lon after this returns."""
    result = find_nearby(
        {"lat": lat, "lon": lon},
        need=need,
        case_types=case_types,
        settings=settings,
    )
    return result, format_nearby_result(result, language, settings=settings)
