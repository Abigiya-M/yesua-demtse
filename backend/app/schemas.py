"""Pydantic v2 models for the AI pipeline and API."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class DangerLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @classmethod
    def rank(cls, level: "DangerLevel | str") -> int:
        order = {cls.LOW: 0, cls.MEDIUM: 1, cls.HIGH: 2}
        if isinstance(level, str):
            level = cls(level)
        return order[level]

    @classmethod
    def max(cls, a: "DangerLevel | str", b: "DangerLevel | str") -> "DangerLevel":
        a_e = cls(a) if isinstance(a, str) else a
        b_e = cls(b) if isinstance(b, str) else b
        return a_e if cls.rank(a_e) >= cls.rank(b_e) else b_e


class CaseType(str, Enum):
    SEXUAL_VIOLENCE = "sexual_violence"
    DOMESTIC_VIOLENCE = "domestic_violence"
    SEXTORTION = "sextortion"
    ONLINE_ABUSE = "online_abuse"
    CHILD_MARRIAGE_OR_ABDUCTION = "child_marriage_or_abduction"
    FGM = "fgm"
    TRAFFICKING = "trafficking"
    WORKPLACE_OR_SCHOOL_HARASSMENT = "workplace_or_school_harassment"
    ECONOMIC_VIOLENCE = "economic_violence"
    OTHER_GBV = "other_gbv"
    NOT_GBV_OR_UNCLEAR = "not_gbv_or_unclear"


class LanguageCode(str, Enum):
    AM = "am"
    EN = "en"
    LATIN_AM = "latin_am"


class CallType(str, Enum):
    TRIAGE = "triage"
    REPLY = "reply"
    SAFETY = "safety"
    LANG = "lang"


# --- LLM structured outputs -------------------------------------------------


class TriageLLMOutput(BaseModel):
    """Schema passed to Gemini for triage structured output."""

    language: LanguageCode
    types: list[CaseType] = Field(min_length=1)
    danger_level: DangerLevel
    minor_flag: bool
    selfharm_flag: bool
    unsure: bool


class LangLLMOutput(BaseModel):
    language: Literal["en", "latin_am"]


class ReplyLLMOutput(BaseModel):
    reply: str
    fact_ids_used: list[str] = Field(default_factory=list)
    needs_human: bool = False


class SafetyLLMOutput(BaseModel):
    pass_: bool = Field(alias="pass")
    failed_items: list[int] = Field(default_factory=list)
    note: str = ""

    model_config = {"populate_by_name": True}


# --- Pipeline / domain models -----------------------------------------------


class TriageResult(BaseModel):
    types: list[CaseType]
    level: DangerLevel
    minor_flag: bool = False
    selfharm_flag: bool = False
    unsure: bool = False
    rule_hits: list[str] = Field(default_factory=list)
    fallback_used: bool = False
    detected_language: LanguageCode | None = None


class Fact(BaseModel):
    id: str
    kind: str
    title: str
    text_am: str
    text_en: str
    source: str
    version_date: date | str
    last_verified: date | str | None = None
    verified_by: str | None = None
    case_types: list[CaseType] = Field(default_factory=list)

    @field_validator("version_date", "last_verified", mode="before")
    @classmethod
    def _coerce_date(cls, v: Any) -> Any:
        if v is None or v == "":
            return None
        return v


class PlaybookStep(BaseModel):
    id: str
    text_am: str
    text_en: str
    required_fact_kinds: list[str] = Field(default_factory=list)
    options: list[dict[str, Any]] = Field(default_factory=list)
    reviewed_by: str | None = None


class Playbook(BaseModel):
    id: str
    title: str
    case_types: list[CaseType] = Field(default_factory=list)
    steps: list[PlaybookStep]
    reviewed_by: str | None = None


class SafetyCheckResult(BaseModel):
    passed: bool
    failed_items: list[str | int] = Field(default_factory=list)
    draft_replaced: bool = False


class SourceCitation(BaseModel):
    fact_id: str
    source: str
    version_date: date | str
    label_en: str = "This is information, not legal advice."
    # VERIFY: confirm Amharic wording with a native speaker / legal reviewer.
    label_am: str = "[VERIFY] ይህ መረጃ ነው እንጂ ሕጋዊ ምክር አይደለም።"


class ReplyPayload(BaseModel):
    reply: str
    options: list[dict[str, Any]] = Field(default_factory=list)
    level: DangerLevel
    needs_human: bool = False
    sources: list[SourceCitation] = Field(default_factory=list)
    session_id: str | None = None
    fallback_used: bool = False
    case_types: list[CaseType] = Field(default_factory=list)


class MessageRequest(BaseModel):
    session_id: str | None = None
    text: str = Field(min_length=1)
    channel: Literal["web", "api", "telegram", "other"] = "api"
    language_setting: Literal["am", "en"] = "en"
    option: str | None = None
    region: str | None = None


class MessageResponse(ReplyPayload):
    pass


class RightsQuery(BaseModel):
    case_type: CaseType | None = None
    language: Literal["am", "en"] = "en"
    q: str | None = None


class ShelterQuery(BaseModel):
    town: str | None = None
    need: str | None = None


class ServiceEntry(BaseModel):
    id: str
    name: str
    type: str
    town: str | None = None
    phone: str | None = None
    intake_route: str | None = None
    # Street addresses for shelters must never be exposed via API.
    address: str | None = None
    verified_by: str | None = None
    last_verified: date | str | None = None
    needs: list[str] = Field(default_factory=list)


class AnonymousEvent(BaseModel):
    timestamp: datetime
    region: str | None = None
    case_types: list[CaseType] = Field(default_factory=list)
    level: DangerLevel | None = None
    referral_human: bool = False
    referral_shelter: bool = False
    event_kind: str = "message"
    # Never include message text or person identifiers.


class HealthResponse(BaseModel):
    status: str
    version: str
    models: dict[str, str]


class LLMCallMetrics(BaseModel):
    """Safe-to-log metadata only — no prompts or response text."""

    call_type: CallType
    model_id: str
    latency_ms: float
    input_tokens: int | None = None
    output_tokens: int | None = None
    error_type: str | None = None
    attempt: int = 1
