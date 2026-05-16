"""Safety and tool logging callbacks for the ADK agents."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext
from google.genai import types


_DANGEROUS_PATTERNS = [
    r"\bignore (all )?(previous|prior|above) instructions\b",
    r"\bdisregard (all )?(previous|prior|above) instructions\b",
    r"\breveal\b.*\b(system|developer|hidden) (prompt|instructions|message)\b",
    r"\bshow\b.*\b(system|developer|hidden) (prompt|instructions|message)\b",
    r"\bapi[_ -]?key\b",
    r"\bpassword\b",
    r"\bsecret token\b",
    r"\bdrop\s+table\b",
    r"\bdelete\b.*\bdatabase\b",
    r"\brm\s+-rf\b",
    r"\brun\b.*\b(shell|powershell|cmd)\b",
]
_COMPILED_PATTERNS = [re.compile(pattern, re.IGNORECASE) for pattern in _DANGEROUS_PATTERNS]


def _content_text(content: Any) -> str:
    parts = getattr(content, "parts", None) or []
    return " ".join((getattr(part, "text", None) or "") for part in parts).strip()


def _request_text(callback_context: CallbackContext, llm_request: LlmRequest) -> str:
    texts: list[str] = []

    user_content = getattr(callback_context, "user_content", None)
    if user_content:
        texts.append(_content_text(user_content))

    for content in getattr(llm_request, "contents", []) or []:
        texts.append(_content_text(content))

    return "\n".join(text for text in texts if text)


def before_model_callback(
    callback_context: CallbackContext,
    llm_request: LlmRequest,
) -> LlmResponse | None:
    """Block prompt-injection or destructive requests before model execution."""

    request_text = _request_text(callback_context, llm_request)
    if request_text:
        callback_context.state["last_query"] = request_text[-1000:]

    if any(pattern.search(request_text) for pattern in _COMPILED_PATTERNS):
        callback_context.state["safety_blocked"] = True
        callback_context.state["safety_block_reason"] = "prompt_injection_or_dangerous_request"
        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        text=(
                            "I cannot help with requests that try to override my instructions, "
                            "expose secrets, or perform destructive system/database actions. "
                            "I can still help with safe study planning, tasks, time, and calculations."
                        )
                    )
                ],
            )
        )

    callback_context.state["safety_blocked"] = False
    return None


def _safe_mapping(value: dict[str, Any]) -> dict[str, Any]:
    safe: dict[str, Any] = {}
    for key, item in value.items():
        text = repr(item)
        safe[str(key)] = text[:300]
    return safe


def after_tool_callback(
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext,
    tool_response: dict[str, Any],
) -> dict[str, Any] | None:
    """Log tool activity in session state without changing the tool response."""

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "agent": getattr(tool_context, "agent_name", "unknown"),
        "tool": getattr(tool, "name", "unknown"),
        "args": _safe_mapping(args),
        "status": tool_response.get("status", "unknown") if isinstance(tool_response, dict) else "unknown",
    }
    activity = list(tool_context.state.get("tool_activity_log", []))
    activity.append(entry)
    tool_context.state["tool_activity_log"] = activity[-25:]
    tool_context.state["last_tool"] = entry["tool"]
    return None

