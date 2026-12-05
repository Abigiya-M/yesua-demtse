"""Playbook engine and session-store tests."""

from __future__ import annotations

import pytest

from app.data_loaders import load_playbooks
from app.playbooks import (
    InMemorySessionStore,
    InvalidOption,
    PlaybookEngine,
    validate_playbook_opening,
)
from app.schemas import CaseType


@pytest.fixture
def engine(settings):
    playbooks = load_playbooks(settings=settings)
    store = InMemorySessionStore()
    return PlaybookEngine(playbooks=playbooks, store=store, settings=settings)


def test_playbooks_load_and_open_with_required_checks(settings):
    playbooks = load_playbooks(settings=settings)
    assert set(playbooks) >= {"domestic_violence", "sexual_violence", "sextortion"}
    for pb in playbooks.values():
        assert validate_playbook_opening(pb) == []
        assert [s.id for s in pb.steps[:3]] == [
            "check_safety",
            "check_minor",
            "check_selfharm",
        ]


def test_select_and_start_at_first_step(engine):
    state = engine.ensure_session(
        "sess-1",
        case_types=[CaseType.DOMESTIC_VIOLENCE],
    )
    assert state.playbook_id == "domestic_violence"
    assert state.step_index == 0
    step = engine.current_step("sess-1")
    assert step is not None
    assert step.id == "check_safety"


def test_advance_only_on_explicit_option(engine):
    engine.ensure_session("sess-2", case_types=[CaseType.SEXUAL_VIOLENCE])
    with pytest.raises(InvalidOption):
        engine.advance("sess-2", "not_a_real_option")

    next_step = engine.advance("sess-2", "safe_now")
    assert next_step.id == "check_minor"
    state = engine.store.get("sess-2")
    assert state is not None
    assert state.step_index == 1


def test_option_next_step_id_override(engine):
    engine.ensure_session("sess-3", playbook_id="domestic_violence")
    # not_safe points back to check_safety
    step = engine.advance("sess-3", "not_safe")
    assert step.id == "check_safety"
    assert engine.store.get("sess-3").step_index == 0


def test_sextortion_selected_for_online_abuse(engine):
    state = engine.ensure_session(
        "sess-4",
        case_types=[CaseType.ONLINE_ABUSE],
    )
    assert state.playbook_id == "sextortion"
