"""Telegram find-help location handling (offline, no network)."""

from __future__ import annotations

import logging

from app.telegram_bot import (
    BTN_CANCEL,
    BTN_CHOOSE,
    BTN_FIND_HELP,
    TelegramNearbyBot,
)


def test_location_produces_results_and_stores_nothing(settings, caplog):
    bot = TelegramNearbyBot(settings=settings)
    opened = bot.open_find_help(42, "en")
    assert opened.reply_keyboard
    assert any(
        row[0].get("request_location") for row in opened.reply_keyboard if row
    )

    # Distinct user pin — must not appear in logs/state (map links may show public place coords).
    user_lat, user_lon = 9.012345, 38.765432
    with caplog.at_level(logging.INFO):
        out = bot.handle_update(
            {
                "update_id": 1,
                "message": {
                    "message_id": 10,
                    "chat": {"id": 42},
                    "location": {"latitude": user_lat, "longitude": user_lon},
                },
            }
        )
    assert out is not None
    assert out.remove_keyboard is True
    assert str(user_lat) not in out.text
    assert str(user_lon) not in out.text
    assert str(user_lat) not in caplog.text
    assert str(user_lon) not in caplog.text
    # No coords retained on bot state
    for st in bot._chats.values():
        assert not hasattr(st, "lat")
        blob = str(st.__dict__)
        assert str(user_lat) not in blob
        assert str(user_lon) not in blob


def test_edited_and_live_location_ignored(settings):
    bot = TelegramNearbyBot(settings=settings)
    assert (
        bot.handle_update(
            {
                "update_id": 2,
                "edited_message": {
                    "chat": {"id": 1},
                    "location": {"latitude": 9.0, "longitude": 38.0},
                },
            }
        )
        is None
    )
    assert (
        bot.handle_update(
            {
                "update_id": 3,
                "message": {
                    "chat": {"id": 1},
                    "location": {"latitude": 9.0, "longitude": 38.0, "live_period": 60},
                },
            }
        )
        is None
    )


def test_keyboard_removed_after_use(settings):
    bot = TelegramNearbyBot(settings=settings)
    bot.open_find_help(7, "en")
    out = bot.handle_update(
        {
            "update_id": 4,
            "message": {
                "chat": {"id": 7},
                "text": BTN_CANCEL,
            },
        }
    )
    assert out is not None
    assert out.remove_keyboard is True


def test_choose_area_inline_towns(settings):
    bot = TelegramNearbyBot(settings=settings)
    bot.open_find_help(8, "en")
    choose = bot.handle_update(
        {
            "update_id": 5,
            "message": {"chat": {"id": 8}, "text": BTN_CHOOSE},
        }
    )
    assert choose is not None
    assert choose.remove_keyboard is True
    assert choose.inline_keyboard
    out = bot.handle_update(
        {
            "update_id": 6,
            "callback_query": {
                "data": "town:addis_ababa",
                "message": {"chat": {"id": 8}},
            },
        }
    )
    assert out is not None
    assert "shelter" in out.text.lower() or "VERIFY" in out.text or "hospital" in out.text.lower()


def test_venue_gets_fixed_text(settings):
    bot = TelegramNearbyBot(settings=settings)
    out = bot.handle_update(
        {
            "update_id": 7,
            "message": {
                "chat": {"id": 9},
                "venue": {"title": "x", "location": {"latitude": 1, "longitude": 2}},
            },
        }
    )
    assert out is not None
    assert "not supported" in out.text.lower() or "VERIFY" in out.text


def test_find_help_button_opens_keyboard(settings):
    bot = TelegramNearbyBot(settings=settings)
    out = bot.handle_update(
        {
            "update_id": 8,
            "message": {"chat": {"id": 11}, "text": BTN_FIND_HELP},
        }
    )
    assert out is not None
    assert out.reply_keyboard
    assert "do not keep" in out.text.lower() or "not keep" in out.text.lower()
