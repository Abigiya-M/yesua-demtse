"""find_nearby eligibility, ranking, shelter path, and privacy tests."""

from __future__ import annotations

from datetime import date

from app.data_loaders import load_services
from app.events import clear_events, get_events
from app.nearby import find_nearby
from app.schemas import CaseType, ServiceKind, ServiceStatus


def test_medical_sexual_violence_requires_post_assault_tag(settings):
    result = find_nearby(
        {"town_id": "addis_ababa"},
        need="medical",
        case_types=[CaseType.SEXUAL_VIOLENCE],
        settings=settings,
        today=date(2026, 12, 5),
    )
    assert result.items
    services = {s.id: s for s in load_services(settings=settings)}
    for item in result.items:
        entry = services[item.id]
        assert "post_assault_care" in [c.lower() for c in entry.capabilities]


def test_shelter_no_distance_or_map_link(settings):
    a = find_nearby(
        {"lat": 9.03, "lon": 38.74},
        need="shelter",
        settings=settings,
        today=date(2026, 12, 5),
    )
    b = find_nearby(
        {"lat": 9.08, "lon": 38.80},
        need="shelter",
        settings=settings,
        today=date(2026, 12, 5),
    )
    assert a.items
    for item in a.items:
        assert item.distance_band is None
        assert item.map_link is None
        assert item.intake_route
    # Same town shelter list regardless of coarse origin inside Addis
    assert [i.id for i in a.items] == [i.id for i in b.items]


def test_closed_excluded_full_flagged_last(settings):
    services = load_services(settings=settings)
    # Inject a closed + full hospital for ranking
    base = next(s for s in services if s.id == "hospital_addis_verify_1")
    closed = base.model_copy(update={"id": "closed_h", "status": ServiceStatus.CLOSED})
    full = base.model_copy(
        update={
            "id": "full_h",
            "status": ServiceStatus.FULL,
            "latitude": 9.031,
            "longitude": 38.741,
        }
    )
    open_one = base.model_copy(
        update={"id": "open_h", "status": ServiceStatus.OPEN, "latitude": 9.032, "longitude": 38.742}
    )
    result = find_nearby(
        {"town_id": "addis_ababa"},
        need="medical",
        services=[closed, full, open_one],
        settings=settings,
        today=date(2026, 12, 5),
        log_gaps=False,
    )
    ids = [i.id for i in result.items]
    assert "closed_h" not in ids
    if "full_h" in ids and "open_h" in ids:
        assert ids.index("open_h") < ids.index("full_h")
        assert any(i.may_be_full for i in result.items if i.id == "full_h")


def test_stale_excluded(settings):
    services = load_services(settings=settings)
    stale = next(s for s in services if s.kind == ServiceKind.HOSPITAL).model_copy(
        update={"id": "stale_h", "last_verified": "2020-01-01"}
    )
    result = find_nearby(
        {"town_id": "addis_ababa"},
        need="medical",
        services=[stale],
        settings=settings,
        today=date(2026, 12, 5),
        log_gaps=False,
    )
    assert result.items == []
    assert result.reason == "no_verified_service"


def test_empty_logs_gap_without_coordinates(settings, caplog):
    clear_events()
    with caplog.at_level("INFO"):
        result = find_nearby(
            {"town_id": "addis_ababa"},
            need="legal",
            services=[],  # force empty
            settings=settings,
            today=date(2026, 12, 5),
        )
    assert result.reason == "no_verified_service"
    events = get_events()
    assert any(e.get("event_kind") == "no_verified_service" for e in events)
    for e in events:
        blob = str(e)
        assert "latitude" not in blob.lower()
        assert "longitude" not in blob.lower()
    assert "9.03" not in caplog.text
    assert "38.74" not in caplog.text
