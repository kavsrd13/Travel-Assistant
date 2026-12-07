"""Adapt Magentic workflow events into per-agent messages and telemetry."""

from collections.abc import AsyncIterator
import logging
from typing import Any

from agent_framework import AgentResponseUpdate

from telemetry_store import record_event

logger = logging.getLogger(__name__)

MANAGER_NAME = "MagenticManager"


def _message_text(data: Any) -> str | None:
    if data is None:
        return None
    if isinstance(data, str):
        return data or None
    if hasattr(data, "agent_response"):
        return _message_text(data.agent_response)
    if isinstance(data, (list, tuple)):
        for message in reversed(data):
            if str(getattr(message, "role", "")) == "assistant":
                text = getattr(message, "text", None)
                if text:
                    return text
        return None
    return getattr(data, "text", None) or None


def _ledger_answer(ledger: dict[str, Any], key: str) -> Any:
    item = ledger.get(key) or {}
    return item.get("answer") if isinstance(item, dict) else None


def _record_orchestrator_event(run_id: str, data: Any) -> None:
    kind = getattr(getattr(data, "event_type", None), "value", "orchestrator")
    content = getattr(data, "content", None)
    details: dict[str, Any] = {"kind": kind}
    sensitive: dict[str, Any] = {}
    if hasattr(content, "to_dict"):
        ledger = content.to_dict()
        details.update(
            {
                "request_satisfied": _ledger_answer(ledger, "is_request_satisfied"),
                "in_loop": _ledger_answer(ledger, "is_in_loop"),
                "making_progress": _ledger_answer(ledger, "is_progress_being_made"),
                "next_speaker": _ledger_answer(ledger, "next_speaker"),
            }
        )
        sensitive["instruction"] = _ledger_answer(ledger, "instruction_or_question")
        sensitive["ledger"] = ledger
    else:
        sensitive["plan"] = getattr(content, "text", None)
    try:
        record_event(
            run_id=run_id,
            agent_name=MANAGER_NAME,
            event_type="orchestrator",
            status="completed",
            details=details,
            sensitive_details=sensitive,
        )
    except Exception:
        logger.exception("Failed to record orchestrator event")


def _record_agent_message(run_id: str, agent_name: str, text: str, final: bool) -> None:
    try:
        record_event(
            run_id=run_id,
            agent_name=agent_name,
            event_type="agent_message",
            status="completed",
            output_text=text,
            details={"final": final},
        )
    except Exception:
        logger.exception("Failed to record agent message")


async def stream_agent_messages(
    workflow: Any, task: str, run_id: str | None = None
) -> AsyncIterator[tuple[str, str]]:
    """Yield (agent_name, text) once per completed agent message."""
    stream = workflow.run(task, stream=True)
    pending: tuple[str, str | None] | None = None
    parts: list[str] = []
    emitted_final = False

    def flush() -> tuple[str, str] | None:
        nonlocal pending, parts, emitted_final
        if pending is None:
            return None
        name, text = pending[0], "".join(parts).strip()
        final = name == MANAGER_NAME
        pending, parts = None, []
        if not text:
            return None
        emitted_final = emitted_final or final
        if run_id:
            _record_agent_message(run_id, name, text, final)
        return name, text

    async for event in stream:
        event_type = getattr(event, "type", None)
        if event_type == "magentic_orchestrator":
            if run_id:
                _record_orchestrator_event(run_id, event.data)
            continue
        if event_type not in ("intermediate", "output"):
            continue

        name = MANAGER_NAME if event_type == "output" else (event.executor_id or "Agent")
        if isinstance(event.data, AgentResponseUpdate):
            key = (name, event.data.message_id)
            if pending != key:
                message = flush()
                if message:
                    yield message
                pending = key
            parts.append(event.data.text or "")
            continue

        message = flush()
        if message:
            yield message
        text = _message_text(event.data)
        if text:
            pending, parts = (name, None), [text]
            message = flush()
            if message:
                yield message

    message = flush()
    if message:
        yield message

    if not emitted_final:
        try:
            outputs = (await stream.get_final_response()).get_outputs()
            text = _message_text(outputs[-1]) if outputs else None
        except Exception:
            logger.exception("Could not read the final workflow response")
            text = None
        if text:
            if run_id:
                _record_agent_message(run_id, MANAGER_NAME, text, True)
            yield MANAGER_NAME, text
