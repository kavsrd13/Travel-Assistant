"""Agent Framework middleware that records tool calls and model usage."""

from collections.abc import Mapping
from datetime import datetime, timezone
import logging
import time
from typing import Any

from agent_framework import ChatMiddleware, FunctionMiddleware

from telemetry_store import clip_text, record_event, to_plain

logger = logging.getLogger(__name__)


def _safe_record(**kwargs: Any) -> None:
    """Telemetry must never break an agent run."""
    try:
        record_event(**kwargs)
    except Exception:
        logger.exception("Failed to record telemetry event")


def _usage_value(usage: Any, key: str) -> int | None:
    if usage is None:
        return None
    value = usage.get(key) if isinstance(usage, Mapping) else getattr(usage, key, None)
    return value if isinstance(value, int) else None


def summarize_message(message: Any) -> dict[str, Any]:
    parts: list[dict[str, Any]] = []
    for content in getattr(message, "contents", None) or []:
        kind = getattr(content, "type", None)
        if kind == "text":
            parts.append({"type": "text", "text": clip_text(getattr(content, "text", ""))})
        elif kind == "function_call":
            parts.append(
                {
                    "type": "function_call",
                    "name": getattr(content, "name", None),
                    "call_id": getattr(content, "call_id", None),
                    "arguments": to_plain(getattr(content, "arguments", None)),
                }
            )
        elif kind == "function_result":
            parts.append(
                {
                    "type": "function_result",
                    "call_id": getattr(content, "call_id", None),
                    "result": clip_text(str(to_plain(getattr(content, "result", None)))),
                }
            )
        else:
            parts.append({"type": str(kind)})
    return {
        "role": str(getattr(message, "role", "")),
        "author": getattr(message, "author_name", None),
        "parts": parts,
    }


def summarize_response(response: Any) -> dict[str, Any]:
    requested_tools = []
    for message in getattr(response, "messages", None) or []:
        for content in getattr(message, "contents", None) or []:
            if getattr(content, "type", None) == "function_call":
                requested_tools.append(
                    {
                        "name": getattr(content, "name", None),
                        "call_id": getattr(content, "call_id", None),
                        "arguments": to_plain(getattr(content, "arguments", None)),
                    }
                )
    usage = getattr(response, "usage_details", None)
    finish_reason = getattr(response, "finish_reason", None)
    return {
        "text": getattr(response, "text", None) or None,
        "model": getattr(response, "model", None),
        "finish_reason": str(finish_reason) if finish_reason is not None else None,
        "requested_tools": requested_tools,
        "input_tokens": _usage_value(usage, "input_token_count"),
        "output_tokens": _usage_value(usage, "output_token_count"),
        "total_tokens": _usage_value(usage, "total_token_count"),
        "cached_tokens": _usage_value(usage, "cache_read_input_token_count"),
        "reasoning_tokens": _usage_value(usage, "reasoning_output_token_count"),
    }


def _reported_error(result: Any) -> str | None:
    """The bundled tools return {"error": ...} instead of raising; surface that as a failure."""
    plain = to_plain(result)
    if isinstance(plain, list) and plain:
        plain = plain[0]
    if isinstance(plain, dict) and plain.get("error"):
        return str(plain["error"])[:300]
    return None


class ToolAuditMiddleware(FunctionMiddleware):
    """Record each tool call with its arguments, result, latency and outcome."""

    def __init__(self, *, run_id: str, agent_name: str) -> None:
        self.run_id = run_id
        self.agent_name = agent_name

    async def process(self, context: Any, call_next: Any) -> None:
        started_at = datetime.now(timezone.utc)
        started = time.perf_counter()
        arguments = to_plain(context.arguments)
        function = context.function
        details = {"description": getattr(function, "description", None)}
        common = {
            "run_id": self.run_id,
            "agent_name": self.agent_name,
            "event_type": "tool_call",
            "tool_name": function.name,
            "arguments": arguments,
            "started_at": started_at,
        }
        try:
            await call_next()
        except Exception as error:
            _safe_record(
                **common,
                status="failed",
                error_type=type(error).__name__,
                details={**details, "error_message": str(error)[:300]},
                duration_ms=(time.perf_counter() - started) * 1000,
            )
            raise

        reported_error = _reported_error(context.result)
        _safe_record(
            **common,
            status="failed" if reported_error else "completed",
            error_type="ToolReportedError" if reported_error else None,
            details={**details, "error_message": reported_error} if reported_error else details,
            result=context.result,
            duration_ms=(time.perf_counter() - started) * 1000,
        )


class TokenUsageMiddleware(ChatMiddleware):
    """Record every model call, including streamed ones, with usage and output."""

    def __init__(self, *, run_id: str, agent_name: str) -> None:
        self.run_id = run_id
        self.agent_name = agent_name

    async def process(self, context: Any, call_next: Any) -> None:
        started_at = datetime.now(timezone.utc)
        started = time.perf_counter()
        input_messages = [summarize_message(message) for message in context.messages]

        def capture(response: Any) -> Any:
            summary = summarize_response(response)
            _safe_record(
                run_id=self.run_id,
                agent_name=self.agent_name,
                event_type="model_call",
                status="completed",
                started_at=started_at,
                duration_ms=(time.perf_counter() - started) * 1000,
                input_messages=input_messages,
                output_text=summary["text"],
                requested_tools=summary["requested_tools"],
                model=summary["model"],
                finish_reason=summary["finish_reason"],
                input_tokens=summary["input_tokens"],
                output_tokens=summary["output_tokens"],
                total_tokens=summary["total_tokens"],
                cached_tokens=summary["cached_tokens"],
                reasoning_tokens=summary["reasoning_tokens"],
            )
            return response

        try:
            await call_next()
        except Exception as error:
            _safe_record(
                run_id=self.run_id,
                agent_name=self.agent_name,
                event_type="model_call",
                status="failed",
                started_at=started_at,
                error_type=type(error).__name__,
                details={"error_message": str(error)[:300]},
                input_messages=input_messages,
                duration_ms=(time.perf_counter() - started) * 1000,
            )
            raise

        if context.result is None:
            return
        if getattr(context, "stream", False):
            # Streamed responses only have usage once the stream has been fully consumed.
            context.stream_result_transforms.append(capture)
        else:
            capture(context.result)
