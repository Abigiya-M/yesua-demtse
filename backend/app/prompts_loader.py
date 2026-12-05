"""Load editable prompt templates from prompts/ without code changes."""

from __future__ import annotations

from pathlib import Path

from app.config import Settings, get_settings


def prompts_dir(settings: Settings | None = None) -> Path:
    cfg = settings or get_settings()
    return cfg.resolve_path("prompts")


def load_prompt(name: str, settings: Settings | None = None) -> str:
    """Load a prompt file by basename (with or without .txt)."""
    filename = name if name.endswith(".txt") else f"{name}.txt"
    path = prompts_dir(settings) / filename
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def render_prompt(template: str, **vars: str) -> str:
    """Simple {{var}} substitution for prompt templates."""
    out = template
    for key, value in vars.items():
        out = out.replace("{{" + key + "}}", value)
    return out
