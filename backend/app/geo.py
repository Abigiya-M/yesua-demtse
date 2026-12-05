"""Geographic helpers for nearby search.

Never logs or returns the caller's raw input coordinates from these functions —
callers must coarsen first and discard raw values.
"""

from __future__ import annotations

import math
from typing import Any

from app.config import NearbyConfig, Settings, get_settings
from app.schemas import ServiceEntry, ServiceKind


def coarsen(lat: float, lon: float, grid: float | None = None, *, settings: Settings | None = None) -> tuple[float, float]:
    """Round coordinates to a privacy grid (default ~0.01° ≈ 1 km — VERIFY)."""
    cfg = settings or get_settings()
    step = grid if grid is not None else cfg.nearby.grid_degrees
    if step <= 0:
        raise ValueError("grid must be positive")
    return (round(lat / step) * step, round(lon / step) * step)


def valid_in_country(lat: float, lon: float, *, settings: Settings | None = None) -> bool:
    """Rough Ethiopia bounding-box check (VERIFY)."""
    cfg = settings or get_settings()
    box = cfg.nearby.ethiopia_bbox
    return box.lat_min <= lat <= box.lat_max and box.lon_min <= lon <= box.lon_max


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance in kilometres between two (lat, lon) points."""
    lat1, lon1 = a
    lat2, lon2 = b
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


def band(distance_km: float, step: float = 0.5) -> str:
    """Rounded distance band key for display (language handled by caller).

    Example: 1.2 with step 0.5 → "about_1.5_km"
    """
    if step <= 0:
        step = 0.5
    rounded = math.ceil(max(distance_km, 0.0) / step) * step
    # Avoid ugly floats like 2.0000001
    if abs(rounded - round(rounded)) < 1e-9:
        label = str(int(round(rounded)))
    else:
        label = f"{rounded:.1f}".rstrip("0").rstrip(".")
    return f"about_{label}_km"


def map_link(entry: ServiceEntry, *, settings: Settings | None = None) -> str | None:
    """Build a destination-only map URL. Shelters always return None."""
    if entry.kind == ServiceKind.SHELTER:
        return None
    if not entry.has_coordinates():
        return None
    cfg = settings or get_settings()
    template = cfg.nearby.map_link_template
    return template.format(lat=entry.latitude, lon=entry.longitude)


def nearby_config(settings: Settings | None = None) -> NearbyConfig:
    return (settings or get_settings()).nearby


def format_distance_band_en(band_key: str) -> str:
    """Human English for a band() key. VERIFY copy."""
    # about_2_km → about 2 km
    if band_key.startswith("about_") and band_key.endswith("_km"):
        mid = band_key[len("about_") : -len("_km")]
        return f"about {mid} km"
    return band_key


def format_distance_band_am(band_key: str) -> str:
    """Amharic placeholder for a band() key. VERIFY with native speaker."""
    if band_key.startswith("about_") and band_key.endswith("_km"):
        mid = band_key[len("about_") : -len("_km")]
        return f"[VERIFY] ወደ {mid} ኪ.ሜ"
    return f"[VERIFY] {band_key}"


def discard_location(payload: dict[str, Any]) -> None:
    """Drop location keys from a mutable dict (defense in depth)."""
    for key in ("lat", "lon", "latitude", "longitude", "location", "coords"):
        payload.pop(key, None)
