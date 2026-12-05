"""Pydantic v2 models for the AI pipeline and API."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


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
    # Web client sends `language`; keep language_setting for pipeline/Telegram.
    language: Literal["am", "en"] | None = None
    option: str | None = None
    region: str | None = None
    # Settings preference only — never logged as message content.
    delete_after_hours: int | None = None

    @model_validator(mode="after")
    def _sync_language(self) -> "MessageRequest":
        if self.language in {"am", "en"}:
            self.language_setting = self.language
        return self


class WebSource(BaseModel):
    title: str
    article: str | None = None
    date: str | None = None


class WebMessageResponse(BaseModel):
    """Shape expected by web/src/api/client.ts POST /message."""

    session_id: str
    reply: str
    level: DangerLevel
    escalate: bool
    sources: list[WebSource] = Field(default_factory=list)
    options: list[str] = Field(default_factory=list)


class MessageResponse(ReplyPayload):
    """Full pipeline payload (API / Telegram). Web uses WebMessageResponse."""

    pass


class RightsQuery(BaseModel):
    case_type: CaseType | None = None
    language: Literal["am", "en"] = "en"
    q: str | None = None


class ShelterQuery(BaseModel):
    town: str | None = None
    need: str | None = None


class ServiceKind(str, Enum):
    HOSPITAL = "hospital"
    HEALTH_CENTER = "health_center"
    ONE_STOP_CENTER = "one_stop_center"
    POLICE_STATION = "police_station"
    GENDER_DESK = "gender_desk"
    LEGAL_AID = "legal_aid"
    SHELTER = "shelter"
    HOTLINE = "hotline"


class ServiceStatus(str, Enum):
    OPEN = "open"
    FULL = "full"
    CLOSED = "closed"
    UNKNOWN = "unknown"


# Shelters must never carry location-identifying fields (HARD RULE).
SHELTER_FORBIDDEN_LOCATION_FIELDS = frozenset(
    {
        "latitude",
        "longitude",
        "address_text",
        "address",
        "distance",
        "landmark",
        "neighborhood",
        "neighborhood_description",
    }
)

PUBLIC_PLACE_KINDS = frozenset(
    {
        ServiceKind.HOSPITAL,
        ServiceKind.HEALTH_CENTER,
        ServiceKind.ONE_STOP_CENTER,
        ServiceKind.POLICE_STATION,
        ServiceKind.GENDER_DESK,
        ServiceKind.LEGAL_AID,
    }
)


class ServiceEntry(BaseModel):
    """Verified directory entry for hotlines, public places, and shelters.

    Shelters must not include coordinates, street address, landmark, or distance.
    Public places may include address_text + coordinates for distance ranking.
    """

    id: str
    kind: ServiceKind
    name_am: str
    name_en: str
    town: str | None = None
    # Stable town key for web filters / nearby town picker (e.g. addis_ababa).
    town_id: str | None = None
    region: str | None = None
    phone: str | None = None
    phone_note: str | None = None
    hours_text: str | None = None
    status: ServiceStatus = ServiceStatus.UNKNOWN
    serves: str | None = None
    languages: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)
    verified_by: str | None = None
    last_verified: date | str | None = None
    # Public places only
    address_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    # Shelters / hotlines intake
    intake_route: str | None = None
    # Legacy need tags (kept for existing find_services filters)
    needs: list[str] = Field(default_factory=list)

    @field_validator("last_verified", mode="before")
    @classmethod
    def _coerce_last_verified(cls, v: Any) -> Any:
        if v is None or v == "":
            return None
        return v

    @model_validator(mode="before")
    @classmethod
    def _normalize_legacy_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        raw = dict(data)
        # Accept legacy "type" / "name" / "address" keys from older payloads.
        if "kind" not in raw and "type" in raw:
            raw["kind"] = raw["type"]
        name = raw.get("name")
        if name and not raw.get("name_en"):
            raw["name_en"] = name
        if name and not raw.get("name_am"):
            raw["name_am"] = name
        if raw.get("address") and not raw.get("address_text"):
            raw["address_text"] = raw["address"]
        return raw

    @model_validator(mode="after")
    def _enforce_shelter_and_public_rules(self) -> "ServiceEntry":
        if self.kind == ServiceKind.SHELTER:
            present = []
            if self.latitude is not None:
                present.append("latitude")
            if self.longitude is not None:
                present.append("longitude")
            if self.address_text:
                present.append("address_text")
            if present:
                raise ValueError(
                    "shelter entries must not include location fields: "
                    + ", ".join(present)
                )
        return self

    @property
    def type(self) -> str:
        """Backward-compatible alias for kind."""
        return self.kind.value

    @property
    def name(self) -> str:
        """Default display name (English). Prefer language-aware callers."""
        return self.name_en

    @property
    def address(self) -> str | None:
        """Legacy alias — never use for shelters (always None by validation)."""
        if self.kind == ServiceKind.SHELTER:
            return None
        return self.address_text

    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None


class TownEntry(BaseModel):
    """Public town / sub-city centroid for the area picker (VERIFY placeholders)."""

    id: str
    name_am: str
    name_en: str
    region: str | None = None
    # Public representative coarse centroid only — never a private address.
    latitude: float
    longitude: float
    parent_id: str | None = None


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
