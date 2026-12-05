"""Settings loaded from config.yaml and environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional at runtime
    load_dotenv = None  # type: ignore[assignment]


ROOT_DIR = Path(__file__).resolve().parent.parent

# Load backend/.env if present (never commit secrets).
if load_dotenv is not None:
    load_dotenv(ROOT_DIR / ".env", override=False)


class CallSetting(BaseModel):
    temperature: float = 0.0
    thinking_level: str = "low"


class ModelsConfig(BaseModel):
    triage_model: str = "<EXACT_MODEL_ID>"
    reply_model: str = "<EXACT_MODEL_ID>"
    safety_model: str = "<EXACT_MODEL_ID>"
    lang_model: str = "<EXACT_MODEL_ID>"


class LLMRuntimeConfig(BaseModel):
    timeout_seconds: float = 6.0
    max_retries: int = 1
    store_interactions: bool = False


class SafetySettingEntry(BaseModel):
    type: str
    threshold: str


class LanguageConfig(BaseModel):
    geez_share_threshold: float = 0.15


class EmbeddingsConfig(BaseModel):
    model_name: str = "BAAI/bge-m3"
    min_score: float = 0.35
    top_k: int = 3


class RetrievalConfig(BaseModel):
    vector_backend: str = "memory"
    laws_glob: str = "data/laws/*.json"
    index_path: str = "data/.faiss/laws_index.json"


class PrivacyConfig(BaseModel):
    name_list: list[str] = Field(default_factory=list)


class EthiopiaBBox(BaseModel):
    # VERIFY: rough public bounding box for Ethiopia — reject coordinates outside.
    lat_min: float = 3.4
    lat_max: float = 14.9
    lon_min: float = 33.0
    lon_max: float = 48.0


class NearbyConfig(BaseModel):
    # VERIFY defaults before production.
    grid_degrees: float = 0.01  # ~1 km coarsening
    max_age_days: int = 180
    max_radius_km: float = 15.0
    distance_band_step_km: float = 0.5
    default_k: int = 3
    # Destination-only map link; must never embed the user's location.
    map_link_template: str = (
        "https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}"
    )
    ethiopia_bbox: EthiopiaBBox = Field(default_factory=EthiopiaBBox)


class Settings(BaseModel):
    models: ModelsConfig = Field(default_factory=ModelsConfig)
    call_settings: dict[str, CallSetting] = Field(default_factory=dict)
    llm: LLMRuntimeConfig = Field(default_factory=LLMRuntimeConfig)
    gemini_safety_settings: list[SafetySettingEntry] = Field(default_factory=list)
    language: LanguageConfig = Field(default_factory=LanguageConfig)
    embeddings: EmbeddingsConfig = Field(default_factory=EmbeddingsConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    privacy: PrivacyConfig = Field(default_factory=PrivacyConfig)
    nearby: NearbyConfig = Field(default_factory=NearbyConfig)
    playbooks_directory: str = "data/playbooks"
    services_path: str = "data/services.json"
    towns_path: str = "data/towns.json"
    rules_path: str = "data/rules/danger_rules.yaml"
    danger_level_order: list[str] = Field(default_factory=lambda: ["low", "medium", "high"])
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    database_url: str | None = None
    log_level: str = "INFO"
    config_path: str = "config.yaml"
    gemini_api_key: str | None = None
    root_dir: Path = ROOT_DIR

    def model_id_for(self, call_type: str) -> str:
        mapping = {
            "triage": self.models.triage_model,
            "reply": self.models.reply_model,
            "safety": self.models.safety_model,
            "lang": self.models.lang_model,
        }
        if call_type not in mapping:
            raise KeyError(f"Unknown call type: {call_type}")
        return mapping[call_type]

    def call_setting_for(self, call_type: str) -> CallSetting:
        if call_type in self.call_settings:
            return self.call_settings[call_type]
        # Spec defaults: low thinking for triage and safety; conservative temperature.
        defaults = {
            "triage": CallSetting(temperature=0.0, thinking_level="low"),
            "reply": CallSetting(temperature=0.2, thinking_level="low"),
            "safety": CallSetting(temperature=0.0, thinking_level="low"),
            "lang": CallSetting(temperature=0.0, thinking_level="low"),
        }
        return defaults.get(call_type, CallSetting())

    def resolve_path(self, relative: str) -> Path:
        path = Path(relative)
        if path.is_absolute():
            return path
        return self.root_dir / path

    def model_ids(self) -> dict[str, str]:
        return {
            "triage_model": self.models.triage_model,
            "reply_model": self.models.reply_model,
            "safety_model": self.models.safety_model,
            "lang_model": self.models.lang_model,
        }


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config at {path} must be a mapping")
    return data


def _env_override(models: ModelsConfig) -> ModelsConfig:
    return ModelsConfig(
        triage_model=os.getenv("TRIAGE_MODEL", models.triage_model),
        reply_model=os.getenv("REPLY_MODEL", models.reply_model),
        safety_model=os.getenv("SAFETY_MODEL", models.safety_model),
        lang_model=os.getenv("LANG_MODEL", models.lang_model),
    )


def load_settings(config_path: str | Path | None = None) -> Settings:
    path = Path(config_path or os.getenv("CONFIG_PATH", "config.yaml"))
    if not path.is_absolute():
        path = ROOT_DIR / path

    raw = _load_yaml(path)

    call_settings_raw = raw.get("call_settings") or {}
    call_settings = {
        name: CallSetting.model_validate(cfg) for name, cfg in call_settings_raw.items()
    }

    models = _env_override(ModelsConfig.model_validate(raw.get("models") or {}))
    embeddings = EmbeddingsConfig.model_validate(raw.get("embeddings") or {})
    if os.getenv("EMBEDDING_MODEL"):
        embeddings.model_name = os.getenv("EMBEDDING_MODEL", embeddings.model_name)

    playbooks = raw.get("playbooks") or {}
    services = raw.get("services") or {}
    towns = raw.get("towns") or {}
    rules = raw.get("rules") or {}
    danger = raw.get("danger_levels") or {}
    api = raw.get("api") or {}
    logging_cfg = raw.get("logging") or {}
    postgres = raw.get("postgres") or {}

    dsn_env = postgres.get("dsn_env", "DATABASE_URL")
    database_url = os.getenv(dsn_env) or os.getenv("DATABASE_URL")

    return Settings(
        models=models,
        call_settings=call_settings,
        llm=LLMRuntimeConfig.model_validate(raw.get("llm") or {}),
        gemini_safety_settings=[
            SafetySettingEntry.model_validate(item)
            for item in (raw.get("gemini_safety_settings") or [])
        ],
        language=LanguageConfig.model_validate(raw.get("language") or {}),
        embeddings=embeddings,
        retrieval=RetrievalConfig.model_validate(raw.get("retrieval") or {}),
        privacy=PrivacyConfig.model_validate(raw.get("privacy") or {}),
        nearby=NearbyConfig.model_validate(raw.get("nearby") or {}),
        playbooks_directory=playbooks.get("directory", "data/playbooks"),
        services_path=services.get("path", "data/services.json"),
        towns_path=towns.get("path", "data/towns.json"),
        rules_path=rules.get("path", "data/rules/danger_rules.yaml"),
        danger_level_order=list(danger.get("order") or ["low", "medium", "high"]),
        api_host=api.get("host", "0.0.0.0"),
        api_port=int(api.get("port", 8000)),
        database_url=database_url,
        log_level=logging_cfg.get("level", "INFO"),
        config_path=str(path),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        root_dir=ROOT_DIR,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()


def reload_settings(config_path: str | Path | None = None) -> Settings:
    get_settings.cache_clear()
    if config_path is not None:
        settings = load_settings(config_path)
        # Bypass cache with explicit instance when path overridden in tests.
        return settings
    return get_settings()
