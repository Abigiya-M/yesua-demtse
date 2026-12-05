"""PII scrubber tests — removed values must never be returned or needed."""

from __future__ import annotations

from app.privacy import scrub


def test_scrub_ethiopian_phones():
    samples = [
        "call +251911223344 please",
        "reach 251 911 223 344 now",
        "my number is 0911223344",
        "try 0711223344 tonight",
        "alt 09-112-23344",
    ]
    for text in samples:
        clean, found = scrub(text, name_list=[])
        assert "phone" in found
        assert "[PHONE]" in clean
        assert "911223344" not in clean
        assert "0911223344" not in clean
        assert "+251" not in clean


def test_scrub_email():
    clean, found = scrub("email me at survivor.test@example.com thanks", name_list=[])
    assert "email" in found
    assert "[EMAIL]" in clean
    assert "survivor.test@example.com" not in clean


def test_scrub_long_digit_string():
    clean, found = scrub("id 123456789012 keep secret", name_list=[])
    assert "phone" in found
    assert "[PHONE]" in clean
    assert "123456789012" not in clean


def test_scrub_name_list_and_intro_patterns():
    clean, found = scrub(
        "Hello my name is Almaz and Abebe helped me",
        name_list=["Abebe", "Almaz"],
    )
    assert "name" in found
    assert "[NAME]" in clean
    assert "Almaz" not in clean
    assert "Abebe" not in clean


def test_scrub_amharic_name_intro():
    clean, found = scrub("ሰላም ስሜ አልማዝ ነው", name_list=[])
    assert "name" in found
    assert "[NAME]" in clean
    assert "አልማዝ" not in clean


def test_scrub_exact_place():
    clean, found = scrub(
        "I live in 12 Bole Street near the market",
        name_list=[],
    )
    assert "place" in found
    assert "[PLACE]" in clean
    # Street address fragments must not remain.
    assert "12 Bole Street" not in clean


def test_scrub_does_not_return_removed_values():
    clean, found = scrub(
        "Almaz at 0911223344 / a@b.co lives at 5 Main Road",
        name_list=["Almaz"],
    )
    assert isinstance(found, list)
    assert all(isinstance(x, str) for x in found)
    # found_types are labels only
    assert set(found) <= {"phone", "email", "name", "place"}
    for banned in ("Almaz", "0911223344", "a@b.co", "5 Main Road"):
        assert banned not in clean
        assert banned not in repr(found)


def test_scrub_empty_and_none():
    assert scrub("") == ("", [])
    assert scrub(None) == ("", [])  # type: ignore[arg-type]
