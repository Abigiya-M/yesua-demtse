"""Playbook state machine — plain code, no LLM.

Advance only on explicit option choices. Every playbook starts with safety,
minor, and self-harm check steps.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.data_loaders import load_playbooks
from app.config import Settings, get_settings
from app.schemas import CaseType, Playbook, PlaybookStep

logger = logging.getLogger(__name__)

# Required opening step ids (present in every playbook JSON).
REQUIRED_OPENING_STEPS = ("check_safety", "check_minor", "check_selfharm")


@dataclass
class SessionState:
    session_id: str
    playbook_id: str | None = None
    step_index: int = 0
    emergency_active: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


class SessionStore(ABC):
    @abstractmethod
    def get(self, session_id: str) -> SessionState | None: ...

    @abstractmethod
    def save(self, state: SessionState) -> None: ...

    @abstractmethod
    def delete(self, session_id: str) -> None: ...


class InMemorySessionStore(SessionStore):
    def __init__(self) -> None:
        self._data: dict[str, SessionState] = {}

    def get(self, session_id: str) -> SessionState | None:
        return self._data.get(session_id)

    def save(self, state: SessionState) -> None:
        self._data[state.session_id] = state

    def delete(self, session_id: str) -> None:
        self._data.pop(session_id, None)

    def clear(self) -> None:
        self._data.clear()


_default_store = InMemorySessionStore()


def get_default_store() -> InMemorySessionStore:
    return _default_store


class PlaybookError(Exception):
    pass


class PlaybookNotFound(PlaybookError):
    pass


class InvalidOption(PlaybookError):
    pass


def validate_playbook_opening(playbook: Playbook) -> list[str]:
    """Ensure the first three steps are safety / minor / self-harm checks."""
    problems: list[str] = []
    if len(playbook.steps) < 3:
        problems.append("playbook must start with safety, minor, and self-harm checks")
        return problems
    for idx, expected_id in enumerate(REQUIRED_OPENING_STEPS):
        actual = playbook.steps[idx].id
        if actual != expected_id:
            problems.append(
                f"step[{idx}] expected id={expected_id!r}, got {actual!r}"
            )
    return problems


def select_playbook_id(case_types: list[CaseType] | list[str], playbooks: dict[str, Playbook]) -> str | None:
    """Pick the first playbook whose case_types intersect the triage types."""
    wanted = {
        t.value if isinstance(t, CaseType) else str(t) for t in case_types
    }
    # Prefer specific GBV playbooks over catch-alls.
    priority = [
        "sexual_violence",
        "domestic_violence",
        "sextortion",
    ]
    for pid in priority:
        pb = playbooks.get(pid)
        if not pb:
            continue
        pb_types = {t.value for t in pb.case_types}
        if wanted & pb_types:
            return pid
    for pid, pb in playbooks.items():
        pb_types = {t.value for t in pb.case_types}
        if wanted & pb_types:
            return pid
    return None


class PlaybookEngine:
    """Loads playbooks and advances session state only on explicit options."""

    def __init__(
        self,
        *,
        playbooks: dict[str, Playbook] | None = None,
        store: SessionStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.playbooks = playbooks if playbooks is not None else load_playbooks(settings=self.settings)
        self.store = store or get_default_store()
        for pb in self.playbooks.values():
            problems = validate_playbook_opening(pb)
            if problems:
                logger.warning(
                    "playbook_opening_invalid id=%s problems=%s",
                    pb.id,
                    ";".join(problems),
                )

    def get_playbook(self, playbook_id: str) -> Playbook:
        if playbook_id not in self.playbooks:
            raise PlaybookNotFound(playbook_id)
        return self.playbooks[playbook_id]

    def ensure_session(
        self,
        session_id: str,
        *,
        case_types: list[CaseType] | list[str] | None = None,
        playbook_id: str | None = None,
    ) -> SessionState:
        state = self.store.get(session_id)
        if state is None:
            chosen = playbook_id
            if chosen is None and case_types:
                chosen = select_playbook_id(case_types, self.playbooks)
            state = SessionState(session_id=session_id, playbook_id=chosen, step_index=0)
            self.store.save(state)
            logger.info(
                "session_created session_hash=%s playbook_id=%s",
                _session_hash(session_id),
                chosen,
            )
        elif state.playbook_id is None and (playbook_id or case_types):
            state.playbook_id = playbook_id or select_playbook_id(
                case_types or [], self.playbooks
            )
            self.store.save(state)
        return state

    def current_step(self, session_id: str) -> PlaybookStep | None:
        state = self.store.get(session_id)
        if state is None or not state.playbook_id:
            return None
        playbook = self.get_playbook(state.playbook_id)
        if state.step_index < 0 or state.step_index >= len(playbook.steps):
            return None
        return playbook.steps[state.step_index]

    def step_text(self, step: PlaybookStep, language: str) -> str:
        if language == "am":
            return step.text_am
        return step.text_en

    def options_for_step(self, step: PlaybookStep) -> list[dict[str, Any]]:
        return list(step.options or [])

    def advance(self, session_id: str, option: str) -> PlaybookStep:
        """Advance only when `option` matches an explicit option id on the current step."""
        state = self.store.get(session_id)
        if state is None or not state.playbook_id:
            raise PlaybookError("no active playbook session")
        playbook = self.get_playbook(state.playbook_id)
        if state.step_index >= len(playbook.steps):
            raise PlaybookError("playbook already complete")

        current = playbook.steps[state.step_index]
        allowed = {str(opt.get("id")) for opt in (current.options or [])}
        if option not in allowed:
            raise InvalidOption(f"option {option!r} not offered on step {current.id}")

        # Optional next_step override on the option; else +1.
        chosen = next(opt for opt in current.options if str(opt.get("id")) == option)
        next_index: int
        if "next_step_id" in chosen and chosen["next_step_id"]:
            next_id = str(chosen["next_step_id"])
            next_index = next(
                (i for i, s in enumerate(playbook.steps) if s.id == next_id),
                state.step_index + 1,
            )
        else:
            next_index = state.step_index + 1

        state.step_index = min(next_index, len(playbook.steps))
        self.store.save(state)
        logger.info(
            "playbook_advanced session_hash=%s playbook_id=%s step_index=%s option=%s",
            _session_hash(session_id),
            state.playbook_id,
            state.step_index,
            option,
        )
        if state.step_index >= len(playbook.steps):
            # Return last step as terminal marker; caller may treat as complete.
            return playbook.steps[-1]
        return playbook.steps[state.step_index]

    def set_emergency(self, session_id: str, active: bool = True) -> SessionState:
        state = self.ensure_session(session_id)
        state.emergency_active = active
        self.store.save(state)
        return state


def _session_hash(session_id: str) -> str:
    """Loggable non-reversible-ish token — not the raw session id in full."""
    import hashlib

    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:12]
