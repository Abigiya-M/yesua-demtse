"""Data loader tests for laws and services placeholders."""

from __future__ import annotations

from app.data_loaders import (
    load_laws,
    load_services,
    public_service_view,
    verified_services,
)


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
    assert len(all_services) >= 3
    verified = verified_services(all_services)
    assert all(s.verified_by and s.last_verified for s in verified)
    assert all(s.id != "service_unverified_example" for s in verified)


def test_public_service_view_never_includes_address(settings):
    services = load_services(settings=settings)
    shelter = next(s for s in services if s.type == "shelter" and s.address)
    view = public_service_view(shelter)
    assert "address" not in view
    assert view.get("phone") or view.get("intake_route")
    # Ensure raw address did not leak into any string field
    assert shelter.address not in str(view.values())
