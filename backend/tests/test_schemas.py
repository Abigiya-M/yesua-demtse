"""Schema and danger-level helper tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import (
    CaseType,
    DangerLevel,
    LanguageCode,
    SafetyLLMOutput,
    ServiceEntry,
    ServiceKind,
    TriageLLMOutput,
)


def test_danger_level_max_never_lowers():
    assert DangerLevel.max(DangerLevel.LOW, DangerLevel.HIGH) == DangerLevel.HIGH
    assert DangerLevel.max("high", "medium") == DangerLevel.HIGH
    assert DangerLevel.max("low", "low") == DangerLevel.LOW
    assert DangerLevel.max(DangerLevel.MEDIUM, DangerLevel.LOW) == DangerLevel.MEDIUM


def test_triage_llm_output_requires_types():
    with pytest.raises(ValidationError):
        TriageLLMOutput(
            language=LanguageCode.EN,
            types=[],
            danger_level=DangerLevel.LOW,
            minor_flag=False,
            selfharm_flag=False,
            unsure=False,
        )


def test_safety_output_pass_alias():
    obj = SafetyLLMOutput.model_validate(
        {"pass": False, "failed_items": [1, 3], "note": "blame"}
    )
    assert obj.pass_ is False
    assert obj.failed_items == [1, 3]


def test_case_type_values_match_spec():
    expected = {
        "sexual_violence",
        "domestic_violence",
        "sextortion",
        "online_abuse",
        "child_marriage_or_abduction",
        "fgm",
        "trafficking",
        "workplace_or_school_harassment",
        "economic_violence",
        "other_gbv",
        "not_gbv_or_unclear",
    }
    assert {c.value for c in CaseType} == expected


def test_service_entry_rejects_shelter_coordinates():
    with pytest.raises(ValidationError):
        ServiceEntry.model_validate(
            {
                "id": "s1",
                "kind": "shelter",
                "name_en": "[VERIFY] x",
                "name_am": "[VERIFY] x",
                "latitude": 9.0,
                "longitude": 38.7,
                "intake_route": "[VERIFY] phone",
            }
        )


def test_service_entry_legacy_type_alias():
    entry = ServiceEntry.model_validate(
        {
            "id": "h1",
            "type": "hotline",
            "name": "[VERIFY] Hotline",
            "phone": "[VERIFY] 0000",
            "verified_by": "[VERIFY] x",
            "last_verified": "2026-01-01",
        }
    )
    assert entry.kind == ServiceKind.HOTLINE
    assert entry.name_en.startswith("[VERIFY]")
    assert entry.type == "hotline"
