"""Data loader tests for laws, services, towns, and shelter rejection rules."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from app.data_loaders import (
    ServiceDataValidationError,
    eligible_for_user,
    is_verification_fresh,
    load_laws,
    load_services,
    load_towns,
    public_service_view,
    validate_service_raw,
    verified_services,
)
from app.schemas import ServiceKind, ServiceStatus


def test_load_laws_placeholders(settings):
    laws = load_laws(settings=settings)
    ids = {law.id for law in laws}
    assert "VERIFY_LAW_ID_1" in ids
    assert "VERIFY_LAW_ID_2" in ids
    for law in laws:
        assert "VERIFY" in law.title or "VERIFY" in law.source
        assert law.kind == "law"


def test_load_services_and_verified_filter(settings):
    all_services = load_services(settings=settings)
    assert len(all_services) >= 10
    verified = verified_services(all_services)
    assert all(s.verified_by and s.last_verified for s in verified)
    assert all(s.id != "service_unverified_example" for s in verified)


def test_load_towns(settings):
    towns = load_towns(settings=settings)
    ids = {t.id for t in towns}
    assert "addis_ababa" in ids
    assert "adama" in ids
    for town in towns:
        assert "VERIFY" in town.name_en or "VERIFY" in town.name_am
        assert town.latitude is not None and town.longitude is not None


def test_public_service_view_never_includes_shelter_location(settings):
    services = load_services(settings=settings)
    shelter = next(s for s in services if s.kind == ServiceKind.SHELTER and s.verified_by)
    view = public_service_view(shelter)
    assert "address" not in view
    assert "address_text" not in view
    assert "latitude" not in view
    assert "longitude" not in view
    assert view.get("phone") or view.get("intake_route")
    assert view["kind"] == "shelter"


def test_loader_rejects_shelter_with_latitude():
    with pytest.raises(ServiceDataValidationError, match="location fields"):
        validate_service_raw(
            {
                "id": "bad_shelter_lat",
                "kind": "shelter",
                "name_en": "[VERIFY] bad",
                "name_am": "[VERIFY] bad",
                "town": "[VERIFY] Addis Ababa",
                "phone": "[VERIFY] 0",
                "intake_route": "[VERIFY] phone only",
                "latitude": 9.0,
                "verified_by": "[VERIFY] x",
                "last_verified": "2026-01-01",
            }
        )


def test_loader_rejects_shelter_with_longitude():
    with pytest.raises(ServiceDataValidationError, match="location fields"):
        validate_service_raw(
            {
                "id": "bad_shelter_lon",
                "kind": "shelter",
                "name_en": "[VERIFY] bad",
                "name_am": "[VERIFY] bad",
                "longitude": 38.7,
                "intake_route": "[VERIFY] phone",
            }
        )


def test_loader_rejects_shelter_with_address_text():
    with pytest.raises(ServiceDataValidationError, match="location fields"):
        validate_service_raw(
            {
                "id": "bad_shelter_addr",
                "kind": "shelter",
                "name_en": "[VERIFY] bad",
                "name_am": "[VERIFY] bad",
                "address_text": "[VERIFY] street",
                "intake_route": "[VERIFY] phone",
            }
        )


def test_loader_rejects_shelter_with_legacy_address_or_distance():
    with pytest.raises(ServiceDataValidationError, match="location fields"):
        validate_service_raw(
            {
                "id": "bad_shelter_distance",
                "kind": "shelter",
                "name_en": "[VERIFY] bad",
                "name_am": "[VERIFY] bad",
                "distance": 1.2,
                "intake_route": "[VERIFY] phone",
            }
        )
    with pytest.raises(ServiceDataValidationError, match="location fields"):
        validate_service_raw(
            {
                "id": "bad_shelter_legacy_address",
                "type": "shelter",
                "name": "[VERIFY] bad",
                "address": "[VERIFY] street",
                "intake_route": "[VERIFY] phone",
            }
        )


def test_load_services_file_rejects_shelter_with_coords(tmp_path, settings):
    payload = {
        "services": [
            {
                "id": "bad_file_shelter",
                "kind": "shelter",
                "name_en": "[VERIFY] bad",
                "name_am": "[VERIFY] bad",
                "town": "[VERIFY] Addis Ababa",
                "latitude": 9.03,
                "longitude": 38.74,
                "intake_route": "[VERIFY] phone",
                "verified_by": "[VERIFY] x",
                "last_verified": "2026-01-01",
            }
        ]
    }
    path = tmp_path / "bad_services.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ServiceDataValidationError):
        load_services(path, settings=settings)


def test_entry_without_verification_never_in_verified_list(settings):
    services = load_services(settings=settings)
    unverified = next(s for s in services if s.id == "service_unverified_example")
    assert unverified.verified_by is None
    assert unverified.last_verified is None
    verified_ids = {s.id for s in verified_services(services)}
    assert "service_unverified_example" not in verified_ids
    assert not eligible_for_user(unverified, settings=settings)


def test_stale_entry_not_fresh(settings):
    services = load_services(settings=settings)
    entry = next(s for s in services if s.id == "hospital_addis_verify_1")
    stale = entry.model_copy(update={"last_verified": "2020-01-01"})
    assert not is_verification_fresh(stale, settings=settings, today=date(2026, 12, 5))
    assert is_verification_fresh(entry, settings=settings, today=date(2026, 12, 5))


def test_closed_entry_not_eligible(settings):
    services = load_services(settings=settings)
    entry = next(s for s in services if s.id == "hospital_addis_verify_1")
    closed = entry.model_copy(update={"status": ServiceStatus.CLOSED})
    assert not eligible_for_user(closed, settings=settings, today=date(2026, 12, 5))


def test_synthetic_entries_marked_verify(settings):
    services = load_services(settings=settings)
    nearby_ids = [
        s.id
        for s in services
        if s.kind != ServiceKind.HOTLINE and s.id != "service_unverified_example"
    ]
    assert len(nearby_ids) == 10
    for entry in services:
        assert "VERIFY" in entry.name_en or "VERIFY" in (entry.phone or "")


def test_seed_script_refuses_production(monkeypatch):
    from scripts.seed_nearby_services import main

    monkeypatch.setenv("ENV", "production")
    assert main([]) == 2


def test_seed_script_ok_outside_production(monkeypatch):
    from scripts.seed_nearby_services import main

    monkeypatch.delenv("ENV", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    assert main([]) == 0


def test_schema_accepts_valid_public_place():
    entry = validate_service_raw(
        {
            "id": "ok_hospital",
            "kind": "hospital",
            "name_en": "[VERIFY] Hospital",
            "name_am": "[VERIFY] ሆስፒታል",
            "town": "[VERIFY] Addis Ababa",
            "latitude": 9.03,
            "longitude": 38.74,
            "address_text": "[VERIFY] public address",
            "capabilities": ["post_assault_care"],
            "verified_by": "[VERIFY] partner",
            "last_verified": "2026-02-01",
            "status": "open",
        }
    )
    assert entry.kind == ServiceKind.HOSPITAL
    assert entry.has_coordinates()
