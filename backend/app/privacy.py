"""PII scrubber — remove identifiers BEFORE any text goes to an outside model.

Never return or log the removed values. Replacements only: [PHONE], [EMAIL],
[NAME], [PLACE].
"""

from __future__ import annotations

import logging
import re
from typing import Iterable

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

# Ethiopian phone formats: +251..., 251..., 09..., 07...
_PHONE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?<!\w)(?:\+?251[\s\-]*)?(?:0)?(?:9|7)\d{1}[\s\-]?\d{3}[\s\-]?\d{4}(?!\w)"
    ),
    re.compile(r"(?<!\w)\+251[\s\-]?\d{2}[\s\-]?\d{3}[\s\-]?\d{4}(?!\w)"),
    re.compile(r"(?<!\w)251[\s\-]?\d{2}[\s\-]?\d{3}[\s\-]?\d{4}(?!\w)"),
    re.compile(r"(?<!\w)0(?:9|7)\d{8}(?!\w)"),
)

_EMAIL_PATTERN = re.compile(
    r"(?<!\w)[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}(?!\w)"
)

# Long digit strings that are likely IDs / card / account numbers (8+ digits).
_LONG_DIGITS = re.compile(r"(?<!\w)\d[\d\s\-]{7,}\d(?!\w)")

# "my name is X" / "I am X" (Latin) and Amharic "ስሜ X"
_NAME_INTRO_EN = re.compile(
    r"(?i)\b(?:my\s+name\s+is|i\s+am|i'?m|this\s+is)\s+([A-Za-z][A-Za-z\-']{1,40})\b"
)
_NAME_INTRO_AM = re.compile(
    r"(ስሜ|የኔ\s*ስም)\s*[:\-]?\s*([\u1200-\u137FA-Za-z][\u1200-\u137FA-Za-z\-']{0,40})"
)

# Exact place cues — generalize to [PLACE] (street-ish / "I live in X" patterns).
_PLACE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?i)\b(?:i\s+live\s+(?:in|at)|i\s+am\s+(?:in|at)|address\s*(?:is|:)|"
        r"located\s+(?:in|at)|near)\s+([A-Za-z0-9][A-Za-z0-9\s,\-./]{2,60})"
    ),
    re.compile(
        r"(?i)\b\d{1,5}\s+[A-Za-z][A-Za-z\s]{1,40}"
        r"(?:street|st\.?|road|rd\.?|avenue|ave\.?|kebele|woreda)\b"
    ),
)

FoundTypes = list[str]


def _unique_append(found: FoundTypes, kind: str) -> None:
    if kind not in found:
        found.append(kind)


def _replace_pattern(
    text: str,
    pattern: re.Pattern[str],
    token: str,
    found: FoundTypes,
    kind: str,
    *,
    group: int | None = None,
) -> str:
    def _sub(match: re.Match[str]) -> str:
        _unique_append(found, kind)
        if group is None:
            return token
        # Keep surrounding context; replace only the captured value.
        start, end = match.span(group)
        full = match.group(0)
        # Rebuild without storing the removed value in logs.
        prefix_len = start - match.start()
        suffix_start = end - match.start()
        return full[:prefix_len] + token + full[suffix_start:]

    return pattern.sub(_sub, text)


def _scrub_name_list(text: str, names: Iterable[str], found: FoundTypes) -> str:
    cleaned = text
    for name in names:
        name = (name or "").strip()
        if len(name) < 2:
            continue
        pattern = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)

        def _sub(_match: re.Match[str], _name: str = name) -> str:
            _unique_append(found, "name")
            return "[NAME]"

        cleaned = pattern.sub(_sub, cleaned)
    return cleaned


def scrub(
    text: str,
    *,
    settings: Settings | None = None,
    name_list: Iterable[str] | None = None,
) -> tuple[str, FoundTypes]:
    """Remove phones, emails, long digit strings, names, and exact places.

    Returns (clean_text, found_types) where found_types is e.g.
    ["phone", "email", "name", "place"] — never the removed values.
    """
    if text is None:
        return "", []

    cfg = settings or get_settings()
    names = list(name_list) if name_list is not None else list(cfg.privacy.name_list)
    found: FoundTypes = []
    cleaned = text

    for pattern in _PHONE_PATTERNS:
        cleaned = _replace_pattern(cleaned, pattern, "[PHONE]", found, "phone")

    cleaned = _replace_pattern(cleaned, _EMAIL_PATTERN, "[EMAIL]", found, "email")
    cleaned = _replace_pattern(cleaned, _LONG_DIGITS, "[PHONE]", found, "phone")

    cleaned = _replace_pattern(
        cleaned, _NAME_INTRO_EN, "[NAME]", found, "name", group=1
    )
    cleaned = _replace_pattern(
        cleaned, _NAME_INTRO_AM, "[NAME]", found, "name", group=2
    )
    cleaned = _scrub_name_list(cleaned, names, found)

    for pattern in _PLACE_PATTERNS:
        # Whole match → [PLACE] (do not keep street fragments).
        before = cleaned
        cleaned = pattern.sub("[PLACE]", cleaned)
        if cleaned != before:
            _unique_append(found, "place")

    # Collapse repeated whitespace from removals; do not log original or removed values.
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    if found:
        logger.info("privacy_scrub found_types=%s", ",".join(found))

    return cleaned, found
