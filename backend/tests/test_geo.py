"""geo.py unit tests."""

from __future__ import annotations

from app.geo import band, coarsen, haversine_km, map_link, valid_in_country
from app.schemas import ServiceEntry, ServiceKind


def test_coarsen_rounds_to_grid(settings):
    lat, lon = coarsen(9.03456, 38.74689, grid=0.01, settings=settings)
    assert lat == 9.03
    assert lon == 38.75


def test_reject_outside_ethiopia(settings):
    assert valid_in_country(9.03, 38.74, settings=settings)
    assert not valid_in_country(51.5, -0.12, settings=settings)  # London
    assert not valid_in_country(-1.0, 36.8, settings=settings)  # Nairobi-ish


def test_haversine_and_band():
    d = haversine_km((9.03, 38.74), (9.04, 38.75))
    assert 0 < d < 5
    assert band(1.2, step=0.5) == "about_1.5_km"
    assert band(2.0, step=0.5) == "about_2_km"


def test_map_link_none_for_shelter(settings):
    shelter = ServiceEntry.model_validate(
        {
            "id": "s",
            "kind": "shelter",
            "name_en": "[VERIFY] s",
            "name_am": "[VERIFY] s",
            "intake_route": "[VERIFY] phone",
            "town_id": "addis_ababa",
        }
    )
    assert map_link(shelter, settings=settings) is None
    hospital = ServiceEntry.model_validate(
        {
            "id": "h",
            "kind": "hospital",
            "name_en": "[VERIFY] h",
            "name_am": "[VERIFY] h",
            "latitude": 9.03,
            "longitude": 38.74,
        }
    )
    link = map_link(hospital, settings=settings)
    assert link and "9.03" in link and "38.74" in link
