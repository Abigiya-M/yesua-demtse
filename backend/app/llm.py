"""LLM client interface, Gemini (google-genai) implementation, and Fake client."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.schemas import CallType, LLMCallMetrics

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


# --- Typed failures (never partial text) ------------------------------------


class LLMError(Exception):
    """Base typed LLM failure — pipeline must apply fail-safe."""

    error_type = "llm_error"

    def __init__(self, message: str = "", *, cause: BaseException | None = None) -> None:
        super().__init__(message)
        self.cause = cause


class LLMHTTPError(LLMError):
    error_type = "http_error"


class LLMTimeoutError(LLMError):
    error_type = "timeout"


class LLMEmptyOutputError(LLMError):
    error_type = "empty_output"


class LLMBlockedError(LLMError):
    error_type = "blocked"


class LLMAbnormalFinishError(LLMError):
    error_type = "abnormal_finish"


class LLMInvalidJSONError(LLMError):
    error_type = "invalid_json"


def _classify_exception(exc: BaseException) -> LLMError:
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    if "timeout" in name or "timeout" in msg or "deadline" in msg:
        return LLMTimeoutError(str(exc), cause=exc)
    if any(token in name for token in ("http", "api", "client", "server", "status")):
        return LLMHTTPError(str(exc), cause=exc)
    if "block" in msg or "safety" in msg or "prohibited" in msg:
        return LLMBlockedError(str(exc), cause=exc)
    return LLMHTTPError(str(exc), cause=exc)


# --- Interface --------------------------------------------------------------


class LLMClient(ABC):
    """Hosted LLM interface. Implementations must never log user text."""

    @abstractmethod
    def generate_structured(
        self,
        *,
        call_type: CallType | str,
        prompt: str,
        schema: type[T],
        model_id: str | None = None,
        temperature: float | None = None,
        thinking_level: str | None = None,
    ) -> T:
        """Return a pydantic-validated object or raise a typed LLMError."""

    def close(self) -> None:  # pragma: no cover - optional
        return None


# --- Gemini client (Interactions API, store=false) --------------------------


class GeminiLLMClient(LLMClient):
    """Gemini via google-genai Interactions API.

    - Exact model IDs from config (no aliases).
    - Structured output via response_format schema.
    - store=False (stateless pipeline).
    - Timeout + one retry from config.
    - Logs only model ID, latency, token counts, error type.
    """

    def __init__(self, settings: Settings | None = None, client: Any | None = None) -> None:
        self.settings = settings or get_settings()
        self._client = client
        if self._client is None:
            api_key = self.settings.gemini_api_key
            if not api_key:
                raise RuntimeError(
                    "GEMINI_API_KEY is not set. Use FakeLLMClient for offline tests."
                )
            from google import genai
            from google.genai import types

            timeout_ms = int(self.settings.llm.timeout_seconds * 1000)
            self._client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=timeout_ms),
            )
        self._metrics: list[LLMCallMetrics] = []

    @property
    def metrics(self) -> list[LLMCallMetrics]:
        return list(self._metrics)

    def generate_structured(
        self,
        *,
        call_type: CallType | str,
        prompt: str,
        schema: type[T],
        model_id: str | None = None,
        temperature: float | None = None,
        thinking_level: str | None = None,
    ) -> T:
        ct = CallType(call_type) if not isinstance(call_type, CallType) else call_type
        call_cfg = self.settings.call_setting_for(ct.value)
        resolved_model = model_id or self.settings.model_id_for(ct.value)
        temp = call_cfg.temperature if temperature is None else temperature
        think = call_cfg.thinking_level if thinking_level is None else thinking_level

        attempts = 1 + max(0, self.settings.llm.max_retries)
        last_error: LLMError | None = None

        for attempt in range(1, attempts + 1):
            started = time.perf_counter()
            try:
                parsed, input_tokens, output_tokens = self._one_call(
                    model_id=resolved_model,
                    prompt=prompt,
                    schema=schema,
                    temperature=temp,
                    thinking_level=think,
                )
                latency_ms = (time.perf_counter() - started) * 1000
                self._metrics.append(
                    LLMCallMetrics(
                        call_type=ct,
                        model_id=resolved_model,
                        latency_ms=latency_ms,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        attempt=attempt,
                    )
                )
                logger.info(
                    "llm_ok call_type=%s model_id=%s latency_ms=%.1f "
                    "input_tokens=%s output_tokens=%s attempt=%s",
                    ct.value,
                    resolved_model,
                    latency_ms,
                    input_tokens,
                    output_tokens,
                    attempt,
                )
                return parsed
            except LLMError as err:
                last_error = err
                latency_ms = (time.perf_counter() - started) * 1000
                self._metrics.append(
                    LLMCallMetrics(
                        call_type=ct,
                        model_id=resolved_model,
                        latency_ms=latency_ms,
                        error_type=err.error_type,
                        attempt=attempt,
                    )
                )
                logger.warning(
                    "llm_error call_type=%s model_id=%s latency_ms=%.1f "
                    "error_type=%s attempt=%s",
                    ct.value,
                    resolved_model,
                    latency_ms,
                    err.error_type,
                    attempt,
                )
                if attempt >= attempts:
                    break

        assert last_error is not None
        raise last_error

    def _one_call(
        self,
        *,
        model_id: str,
        prompt: str,
        schema: type[T],
        temperature: float,
        thinking_level: str,
    ) -> tuple[T, int | None, int | None]:
        safety_settings = [
            {"type": entry.type, "threshold": entry.threshold}
            for entry in self.settings.gemini_safety_settings
        ]
        store = bool(self.settings.llm.store_interactions)

        try:
            interaction = self._client.interactions.create(
                model=model_id,
                input=prompt,
                store=store,
                generation_config={
                    "temperature": temperature,
                    "thinking_level": thinking_level,
                },
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema.model_json_schema(),
                },
                safety_settings=safety_settings or None,
            )
        except Exception as exc:  # noqa: BLE001 — map all SDK errors to typed failures
            raise _classify_exception(exc) from exc

        self._assert_not_blocked(interaction)

        text = self._extract_text(interaction)
        if text is None or not str(text).strip():
            raise LLMEmptyOutputError("Model returned empty output")

        try:
            parsed = schema.model_validate_json(text)
        except ValidationError as exc:
            raise LLMInvalidJSONError("Response failed pydantic validation", cause=exc) from exc

        in_tok, out_tok = self._extract_usage(interaction)
        return parsed, in_tok, out_tok

    @staticmethod
    def _assert_not_blocked(interaction: Any) -> None:
        status = getattr(interaction, "status", None)
        if status is not None:
            status_s = str(status).lower()
            if any(tok in status_s for tok in ("block", "safety", "filter", "prohibit")):
                raise LLMBlockedError(f"Response blocked: status={status}")

        # Finish / stop reasons on steps or top-level fields.
        finish = getattr(interaction, "finish_reason", None) or getattr(
            interaction, "stop_reason", None
        )
        if finish is not None:
            finish_s = str(finish).lower()
            if any(tok in finish_s for tok in ("safety", "block", "other", "recitation")):
                raise LLMBlockedError(f"Abnormal/blocked finish: {finish}")
            if finish_s and finish_s not in {
                "stop",
                "end_turn",
                "finish_reason_stop",
                "stop_reason_unspecified",
                "none",
                "",
            }:
                # Treat unknown non-stop finishes as abnormal.
                if "max" in finish_s or "length" in finish_s:
                    raise LLMAbnormalFinishError(f"Abnormal finish reason: {finish}")

        steps = getattr(interaction, "steps", None) or []
        for step in steps:
            step_type = str(getattr(step, "type", "") or "").lower()
            if "block" in step_type or "safety" in step_type:
                raise LLMBlockedError("Safety-filtered step in interaction")

    @staticmethod
    def _extract_text(interaction: Any) -> str | None:
        text = getattr(interaction, "output_text", None)
        if text:
            return str(text)
        # Fallback: concatenate text blocks from steps.
        parts: list[str] = []
        for step in getattr(interaction, "steps", None) or []:
            content = getattr(step, "content", None) or []
            if isinstance(content, str):
                parts.append(content)
                continue
            for block in content:
                if isinstance(block, dict):
                    if block.get("type") == "text" and block.get("text"):
                        parts.append(str(block["text"]))
                else:
                    if getattr(block, "type", None) == "text" and getattr(block, "text", None):
                        parts.append(str(block.text))
        return "\n".join(parts) if parts else None

    @staticmethod
    def _extract_usage(interaction: Any) -> tuple[int | None, int | None]:
        usage = getattr(interaction, "usage", None) or getattr(interaction, "usage_metadata", None)
        if usage is None:
            return None, None
        if isinstance(usage, dict):
            return (
                usage.get("input_tokens") or usage.get("prompt_tokens"),
                usage.get("output_tokens") or usage.get("candidates_tokens"),
            )
        return (
            getattr(usage, "input_tokens", None) or getattr(usage, "prompt_tokens", None),
            getattr(usage, "output_tokens", None) or getattr(usage, "candidates_tokens", None),
        )


# --- Fake client (tests + eval privacy checks) ------------------------------


class FakeLLMClient(LLMClient):
    """Deterministic client that records every prompt for privacy tests.

    Provide either a queue of responses / exceptions, a mapping by call_type,
    or a callable(call_type, prompt, schema) -> BaseModel | Exception.
    """

    def __init__(
        self,
        responses: Sequence[Any] | dict[str, Any] | Callable[..., Any] | None = None,
        *,
        default_factory: Callable[[type[BaseModel]], BaseModel] | None = None,
    ) -> None:
        self._queue: list[Any] = list(responses) if isinstance(responses, Sequence) and not isinstance(
            responses, (str, bytes)
        ) and not isinstance(responses, dict) else []
        self._by_type: dict[str, Any] = dict(responses) if isinstance(responses, dict) else {}
        self._callable = responses if callable(responses) else None
        self._default_factory = default_factory
        self.recorded_inputs: list[dict[str, Any]] = []
        self._metrics: list[LLMCallMetrics] = []

    @property
    def metrics(self) -> list[LLMCallMetrics]:
        return list(self._metrics)

    def enqueue(self, *items: Any) -> None:
        self._queue.extend(items)

    def generate_structured(
        self,
        *,
        call_type: CallType | str,
        prompt: str,
        schema: type[T],
        model_id: str | None = None,
        temperature: float | None = None,
        thinking_level: str | None = None,
    ) -> T:
        ct = CallType(call_type) if not isinstance(call_type, CallType) else call_type
        # Record full prompt so privacy tests can assert no planted PII reached the model.
        self.recorded_inputs.append(
            {
                "call_type": ct.value,
                "prompt": prompt,
                "model_id": model_id,
                "temperature": temperature,
                "thinking_level": thinking_level,
                "schema": schema.__name__,
            }
        )

        started = time.perf_counter()
        try:
            raw = self._next_raw(ct)
            if isinstance(raw, LLMError):
                raise raw
            if isinstance(raw, Exception):
                raise _classify_exception(raw)
            if isinstance(raw, BaseModel):
                if not isinstance(raw, schema):
                    # Re-validate into requested schema when possible.
                    parsed = schema.model_validate(raw.model_dump(by_alias=True))
                else:
                    parsed = raw
            elif isinstance(raw, dict):
                parsed = schema.model_validate(raw)
            elif isinstance(raw, str):
                try:
                    parsed = schema.model_validate_json(raw)
                except ValidationError as exc:
                    raise LLMInvalidJSONError("Fake response failed validation", cause=exc) from exc
            elif raw is None:
                raise LLMEmptyOutputError("Fake client returned empty output")
            else:
                raise LLMInvalidJSONError(f"Unsupported fake response type: {type(raw)!r}")

            latency_ms = (time.perf_counter() - started) * 1000
            self._metrics.append(
                LLMCallMetrics(
                    call_type=ct,
                    model_id=model_id or f"fake:{ct.value}",
                    latency_ms=latency_ms,
                    attempt=1,
                )
            )
            return parsed
        except LLMError as err:
            latency_ms = (time.perf_counter() - started) * 1000
            self._metrics.append(
                LLMCallMetrics(
                    call_type=ct,
                    model_id=model_id or f"fake:{ct.value}",
                    latency_ms=latency_ms,
                    error_type=err.error_type,
                    attempt=1,
                )
            )
            # Never log prompt/response text.
            logger.warning(
                "llm_error call_type=%s model_id=%s latency_ms=%.1f error_type=%s",
                ct.value,
                model_id or f"fake:{ct.value}",
                latency_ms,
                err.error_type,
            )
            raise

    def _next_raw(self, call_type: CallType) -> Any:
        if self._callable is not None:
            return self._callable(call_type)
        if self._queue:
            return self._queue.pop(0)
        if call_type.value in self._by_type:
            item = self._by_type[call_type.value]
            if isinstance(item, list):
                if not item:
                    raise LLMEmptyOutputError(f"No fake responses left for {call_type.value}")
                return item.pop(0)
            return item
        if self._default_factory is not None:
            # default_factory receives schema via closure in tests; not used here without schema.
            raise LLMEmptyOutputError("No fake response configured")
        raise LLMEmptyOutputError(f"No fake response configured for {call_type.value}")

    def all_recorded_prompts(self) -> list[str]:
        return [entry["prompt"] for entry in self.recorded_inputs]
