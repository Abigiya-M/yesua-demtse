"""Config loading tests."""

from __future__ import annotations

from app.config import load_settings


def test_loads_exact_model_ids(settings):
    ids = settings.model_ids()
    assert ids["triage_model"] == "test-triage-exact-id"
    assert settings.call_setting_for("triage").thinking_level == "minimal"
    assert settings.call_setting_for("safety").temperature == 0.0
    assert settings.llm.timeout_seconds == 6
    assert settings.llm.max_retries == 1
    assert settings.llm.store_interactions is False


def test_env_overrides_model_ids(tmp_path, monkeypatch):
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        """
models:
  triage_model: "<EXACT_MODEL_ID>"
  reply_model: "<EXACT_MODEL_ID>"
  safety_model: "<EXACT_MODEL_ID>"
  lang_model: "<EXACT_MODEL_ID>"
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("TRIAGE_MODEL", "models/gemini-exact-triage-001")
    monkeypatch.setenv("REPLY_MODEL", "models/gemini-exact-reply-001")
    loaded = load_settings(cfg)
    assert loaded.models.triage_model == "models/gemini-exact-triage-001"
    assert loaded.models.reply_model == "models/gemini-exact-reply-001"


def test_default_config_yaml_has_placeholders(monkeypatch):
    for key in ("TRIAGE_MODEL", "REPLY_MODEL", "SAFETY_MODEL", "LANG_MODEL"):
        monkeypatch.delenv(key, raising=False)
    loaded = load_settings("config.yaml")
    assert loaded.models.triage_model == "<EXACT_MODEL_ID>"
    assert loaded.call_setting_for("triage").thinking_level == "minimal"
    assert loaded.call_setting_for("safety").thinking_level == "minimal"
