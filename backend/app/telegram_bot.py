"""Telegram "Find help near me" handlers (framework-agnostic).

No python-telegram-bot dependency required for tests. A thin long-poll runner
is available via ``python -m app.telegram_bot`` when TELEGRAM_BOT_TOKEN is set.

Hard rules:
- Location used once in memory then discarded; never logged or stored.
- Live-location and edited locations ignored.
- Shelters never get map links / distances / addresses.
- Never log chat id or message text.
"""

from __future__ import annotations

import hashlib
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Literal

from app.config import Settings, get_settings
from app.data_loaders import load_towns
from app.nearby_format import (
    LOCATION_HONEST_NOTE_AM,
    LOCATION_HONEST_NOTE_EN,
    nearby_for_coords,
    nearby_for_town,
)
from app.pipeline import Pipeline, handle_message
from app.schemas import DangerLevel

logger = logging.getLogger(__name__)

BTN_FIND_HELP = "Find help near me"
BTN_FIND_HELP_AM = "[VERIFY] አቅራቢያ እርዳታ ፈልጊ"
BTN_SHARE = "Share my location"
BTN_SHARE_AM = "[VERIFY] ቦታዬን አጋራ"
BTN_CHOOSE = "Choose my area"
BTN_CHOOSE_AM = "[VERIFY] አካባቢዬን ምረጪ"
BTN_CANCEL = "Cancel"
BTN_CANCEL_AM = "[VERIFY] ሰርዝ"

FIXED_TEXT_ONLY = (
    "Please send text, or use Find help near me. "
    "Photos, venues and other attachments are not supported."
)
FIXED_TEXT_ONLY_AM = (
    "[VERIFY] እባክዎ ጽሑፍ ይላኩ ወይም «አቅራቢያ እርዳታ» ይጠቀሙ። "
    "ፎቶ፣ ቦታ (venue) እና ሌሎች አባሪዎች አይደገፉም።"
)


@dataclass
class TelegramOut:
    """Outbound bot actions — no chat ids stored here by the handler layer."""

    text: str
    reply_keyboard: list[list[dict[str, Any]]] | None = None
    remove_keyboard: bool = False
    inline_keyboard: list[list[dict[str, str]]] | None = None
    # Ephemeral flags for tests / runner (never include coordinates).
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatNearbyState:
    language: Literal["am", "en"] = "en"
    awaiting_location: bool = False
    emergency_block_nearby: bool = False
    nearby_unlocked: bool = False
    case_types: list[str] = field(default_factory=list)


class TelegramNearbyBot:
    """In-memory per-chat UI state only — never stores coordinates or message text."""

    def __init__(
        self,
        *,
        pipeline: Pipeline | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.pipeline = pipeline
        self._chats: dict[str, ChatNearbyState] = {}

    def _chat_key(self, chat_id: int | str) -> str:
        # Hash so logs never need the raw chat id.
        raw = str(chat_id)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def _state(self, chat_id: int | str) -> ChatNearbyState:
        key = self._chat_key(chat_id)
        if key not in self._chats:
            self._chats[key] = ChatNearbyState()
        return self._chats[key]

    def clear_chat(self, chat_id: int | str) -> None:
        self._chats.pop(self._chat_key(chat_id), None)

    def find_help_keyboard(self, language: Literal["am", "en"] = "en") -> list[list[dict[str, Any]]]:
        if language == "am":
            return [
                [{"text": BTN_SHARE_AM, "request_location": True}],
                [{"text": BTN_CHOOSE_AM}],
                [{"text": BTN_CANCEL_AM}],
            ]
        return [
            [{"text": BTN_SHARE, "request_location": True}],
            [{"text": BTN_CHOOSE}],
            [{"text": BTN_CANCEL}],
        ]

    def open_find_help(self, chat_id: int | str, language: Literal["am", "en"] = "en") -> TelegramOut:
        state = self._state(chat_id)
        state.language = language
        state.awaiting_location = True
        note = LOCATION_HONEST_NOTE_AM if language == "am" else LOCATION_HONEST_NOTE_EN
        intro = (
            "Find help near me. Choose one option below."
            if language != "am"
            else "[VERIFY] አቅራቢያ እርዳታ። ከታች አንዱን ይምረጡ።"
        )
        if state.emergency_block_nearby and not state.nearby_unlocked:
            hotline_prompt = (
                "Emergency numbers come first. Nearby places unlock after you choose "
                "“Show places near me” in chat, or Cancel."
                if language != "am"
                else "[VERIFY] የአደጋ ጊዜ ቁጥሮች መጀመሪያ ናቸው።"
            )
            return TelegramOut(
                text=f"{hotline_prompt}\n\n{note}",
                reply_keyboard=[[{"text": BTN_CANCEL if language == "en" else BTN_CANCEL_AM}]],
                meta={"blocked_emergency": True},
            )
        logger.info("tg_find_help_opened chat_hash=%s", self._chat_key(chat_id))
        return TelegramOut(
            text=f"{intro}\n\n{note}",
            reply_keyboard=self.find_help_keyboard(language),
            meta={"awaiting_location": True},
        )

    def handle_update(self, update: dict[str, Any]) -> TelegramOut | None:
        """Process one Telegram update dict. Returns None when ignored."""
        if "edited_message" in update:
            logger.info("tg_ignore_edited_location")
            return None

        message = update.get("message") or update.get("callback_query", {}).get("message")
        callback = update.get("callback_query")

        if callback:
            return self._on_callback(callback)

        if not message:
            return None

        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        if chat_id is None:
            return None

        # Ignore live location updates (typically have live_period).
        loc = message.get("location")
        if loc is not None and message.get("edit_date"):
            logger.info("tg_ignore_edited_location")
            return None
        if loc is not None and loc.get("live_period"):
            logger.info("tg_ignore_live_location")
            return None

        if message.get("venue") or message.get("photo") or message.get("document"):
            lang = self._state(chat_id).language
            return TelegramOut(
                text=FIXED_TEXT_ONLY_AM if lang == "am" else FIXED_TEXT_ONLY,
                remove_keyboard=False,
            )

        if loc is not None:
            return self._on_location(chat_id, loc)

        text = (message.get("text") or "").strip()
        if not text:
            return None
        return self._on_text(chat_id, text, message)

    def _on_text(self, chat_id: int | str, text: str, message: dict[str, Any]) -> TelegramOut:
        state = self._state(chat_id)
        lang = state.language
        # Language hint from Telegram
        if (message.get("from") or {}).get("language_code", "").startswith("am"):
            state.language = "am"
            lang = "am"

        if text in {BTN_FIND_HELP, BTN_FIND_HELP_AM, "/find_help"}:
            return self.open_find_help(chat_id, lang)

        if text in {BTN_CANCEL, BTN_CANCEL_AM}:
            state.awaiting_location = False
            return TelegramOut(
                text="Cancelled." if lang == "en" else "[VERIFY] ተሰርዟል።",
                remove_keyboard=True,
            )

        if text in {BTN_CHOOSE, BTN_CHOOSE_AM}:
            state.awaiting_location = False
            rows = []
            for town in load_towns(settings=self.settings):
                if town.parent_id:
                    continue
                label = town.name_am if lang == "am" else town.name_en
                rows.append([{"text": label, "callback_data": f"town:{town.id}"}])
            return TelegramOut(
                text=(
                    "Choose your area:"
                    if lang == "en"
                    else "[VERIFY] አካባቢዎን ይምረጡ:"
                ),
                remove_keyboard=True,
                inline_keyboard=rows,
            )

        if text in {BTN_SHARE, BTN_SHARE_AM}:
            # User tapped the label without sharing — remind them.
            note = LOCATION_HONEST_NOTE_AM if lang == "am" else LOCATION_HONEST_NOTE_EN
            return TelegramOut(
                text=note,
                reply_keyboard=self.find_help_keyboard(lang),
            )

        # Ordinary chat → pipeline (never log text)
        session_id = f"tg-{self._chat_key(chat_id)}"
        payload = handle_message(
            session_id=session_id,
            text=text,
            channel="telegram",
            language_setting=lang,
            pipeline=self.pipeline,
            settings=self.settings,
        )
        state.case_types = [t.value for t in payload.case_types]
        # High-danger / crisis options → withhold nearby until she unlocks.
        if payload.level == DangerLevel.HIGH or any(
            isinstance(o, dict) and o.get("id") == "continue" for o in payload.options
        ):
            state.emergency_block_nearby = True
            state.nearby_unlocked = False
        # Surface find_help as a reply keyboard row when offered
        kb = None
        if any(isinstance(o, dict) and o.get("id") == "find_help" for o in payload.options):
            kb = [[{"text": BTN_FIND_HELP if lang == "en" else BTN_FIND_HELP_AM}]]
        return TelegramOut(text=payload.reply, reply_keyboard=kb)

    def _on_location(self, chat_id: int | str, loc: dict[str, Any]) -> TelegramOut:
        state = self._state(chat_id)
        lang = state.language
        state.awaiting_location = False

        if state.emergency_block_nearby and not state.nearby_unlocked:
            # Drop any coords without using them.
            return TelegramOut(
                text=(
                    "Emergency numbers come first. Nearby results stay hidden until you choose."
                    if lang == "en"
                    else "[VERIFY] የአደጋ ጊዜ ቁጥሮች መጀመሪያ ናቸው።"
                ),
                remove_keyboard=True,
                meta={"blocked_emergency": True},
            )

        try:
            lat = float(loc["latitude"])
            lon = float(loc["longitude"])
        except (KeyError, TypeError, ValueError):
            return TelegramOut(
                text="\n".join(
                    __import__("app.nearby_format", fromlist=["hotline_lines"]).hotline_lines(
                        lang, self.settings
                    )
                ),
                remove_keyboard=True,
                meta={"fail_safe": True},
            )

        try:
            _result, text = nearby_for_coords(
                lat,
                lon,
                need="any",
                language=lang,
                case_types=state.case_types or None,
                settings=self.settings,
            )
        finally:
            # HARD RULE: discard immediately; never store.
            lat = 0.0
            lon = 0.0
            del lat, lon

        logger.info("tg_nearby_from_location chat_hash=%s", self._chat_key(chat_id))
        return TelegramOut(text=text, remove_keyboard=True, meta={"had_results": bool(_result.items)})

    def _on_callback(self, callback: dict[str, Any]) -> TelegramOut | None:
        data = callback.get("data") or ""
        message = callback.get("message") or {}
        chat_id = (message.get("chat") or {}).get("id")
        if chat_id is None:
            return None
        state = self._state(chat_id)
        lang = state.language

        if data == "show_nearby":
            state.nearby_unlocked = True
            state.emergency_block_nearby = False
            return self.open_find_help(chat_id, lang)

        if data.startswith("town:"):
            town_id = data.split(":", 1)[1]
            if state.emergency_block_nearby and not state.nearby_unlocked:
                return TelegramOut(
                    text=(
                        "Emergency numbers come first."
                        if lang == "en"
                        else "[VERIFY] የአደጋ ጊዜ ቁጥሮች መጀመሪያ ናቸው።"
                    ),
                    remove_keyboard=True,
                )
            _result, text = nearby_for_town(
                town_id,
                need="any",
                language=lang,
                case_types=state.case_types or None,
                settings=self.settings,
            )
            logger.info("tg_nearby_from_town chat_hash=%s town=%s", self._chat_key(chat_id), town_id)
            return TelegramOut(text=text, remove_keyboard=True)

        return None


def _run_polling() -> None:
    """Minimal long-poll runner using httpx (optional)."""
    import httpx

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN to run the Telegram bot")
    bot = TelegramNearbyBot()
    base = f"https://api.telegram.org/bot{token}"
    offset = 0
    logger.info("telegram_polling_start")
    with httpx.Client(timeout=60.0) as client:
        while True:
            resp = client.get(
                f"{base}/getUpdates",
                params={"offset": offset, "timeout": 50},
            )
            resp.raise_for_status()
            for upd in resp.json().get("result") or []:
                offset = max(offset, int(upd["update_id"]) + 1)
                out = bot.handle_update(upd)
                if out is None:
                    continue
                message = upd.get("message") or (upd.get("callback_query") or {}).get("message") or {}
                chat_id = (message.get("chat") or {}).get("id")
                if chat_id is None:
                    continue
                payload: dict[str, Any] = {"chat_id": chat_id, "text": out.text[:4000]}
                if out.remove_keyboard:
                    payload["reply_markup"] = {"remove_keyboard": True}
                elif out.reply_keyboard is not None:
                    payload["reply_markup"] = {
                        "keyboard": out.reply_keyboard,
                        "one_time_keyboard": True,
                        "resize_keyboard": True,
                    }
                elif out.inline_keyboard is not None:
                    payload["reply_markup"] = {"inline_keyboard": out.inline_keyboard}
                # Never log payload text or chat id
                client.post(f"{base}/sendMessage", json=payload)
                logger.info("tg_sent chat_hash=%s", bot._chat_key(chat_id))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    _run_polling()
