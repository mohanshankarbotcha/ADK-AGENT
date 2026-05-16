"""Custom tools exposed to the ADK agents."""

from __future__ import annotations

import ast
import operator
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from google.adk.tools import ToolContext

from .db import add_task_db, get_tasks_db


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def get_current_time(timezone_name: str = "UTC") -> dict[str, Any]:
    """Return the current date and time for an IANA timezone such as UTC or Asia/Kolkata."""

    try:
        if timezone_name.strip().lower() in {"", "local", "system"}:
            now = datetime.now().astimezone()
            zone = str(now.tzinfo)
        else:
            zone_info = ZoneInfo(timezone_name.strip())
            now = datetime.now(zone_info)
            zone = timezone_name.strip()
    except ZoneInfoNotFoundError:
        return {
            "status": "error",
            "message": f"Unknown timezone '{timezone_name}'. Use an IANA name like UTC, Asia/Kolkata, or America/New_York.",
        }

    return {
        "status": "success",
        "timezone": zone,
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "iso": now.isoformat(timespec="seconds"),
    }


def _safe_eval(node: ast.AST) -> int | float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Only numeric constants are allowed.")
        return node.value

    if isinstance(node, ast.BinOp):
        operator_type = type(node.op)
        if operator_type not in _BINARY_OPERATORS:
            raise ValueError("Unsupported arithmetic operator.")
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        if operator_type is ast.Pow and abs(right) > 10:
            raise ValueError("Exponent is too large for this assistant.")
        return _BINARY_OPERATORS[operator_type](left, right)

    if isinstance(node, ast.UnaryOp):
        operator_type = type(node.op)
        if operator_type not in _UNARY_OPERATORS:
            raise ValueError("Unsupported unary operator.")
        return _UNARY_OPERATORS[operator_type](_safe_eval(node.operand))

    raise ValueError("Expression can only contain numbers and arithmetic operators.")


def calculate(expression: str) -> dict[str, Any]:
    """Safely calculate an arithmetic expression without using eval."""

    cleaned_expression = expression.strip()
    if not cleaned_expression:
        return {"status": "error", "message": "Provide an arithmetic expression to calculate."}
    if len(cleaned_expression) > 200:
        return {"status": "error", "message": "Expression is too long."}

    try:
        parsed = ast.parse(cleaned_expression, mode="eval")
        result = _safe_eval(parsed)
    except ZeroDivisionError:
        return {"status": "error", "message": "Division by zero is not allowed."}
    except (SyntaxError, ValueError, TypeError, OverflowError) as exc:
        return {"status": "error", "message": str(exc)}

    return {
        "status": "success",
        "expression": cleaned_expression,
        "result": result,
    }


def study_tip(
    tool_context: ToolContext,
    subject: str = "general study",
    goal: str = "understanding",
) -> dict[str, Any]:
    """Return a practical study tip and remember the current subject in session state."""

    normalized_subject = subject.strip() or "general study"
    normalized_goal = goal.strip() or "understanding"
    tool_context.state["current_subject"] = normalized_subject

    subject_tips = {
        "math": "Work one example slowly, then solve two similar problems without looking at the solution.",
        "science": "Turn each concept into a cause-and-effect chain, then explain the chain aloud.",
        "history": "Build a mini timeline and write one sentence about why each event changed the next one.",
        "programming": "Write a tiny runnable example, break it deliberately, then explain the error.",
        "english": "Annotate one paragraph for claim, evidence, tone, and word choice before writing your answer.",
    }
    fallback_tip = "Use active recall: close your notes, write what you remember, then check and repair the gaps."
    tip = subject_tips.get(normalized_subject.lower(), fallback_tip)

    return {
        "status": "success",
        "subject": normalized_subject,
        "goal": normalized_goal,
        "tip": tip,
        "next_step": f"Spend 20 minutes applying this to {normalized_goal}, then summarize the result in 3 bullets.",
    }


def add_task(
    tool_context: ToolContext,
    title: str,
    due_date: str = "",
    priority: str = "medium",
) -> dict[str, Any]:
    """Add a student task to SQLite and mirror it into ADK session state."""

    cleaned_title = title.strip()
    if not cleaned_title:
        return {"status": "error", "message": "Task title cannot be empty."}

    task = add_task_db(
        title=cleaned_title,
        due_date=due_date,
        priority=priority,
    )
    session_tasks = list(tool_context.state.get("tasks", []))
    session_tasks.append(task)
    tool_context.state["tasks"] = session_tasks
    tool_context.state["last_task_id"] = task["id"]

    return {
        "status": "success",
        "message": "Task added.",
        "task": task,
    }


def view_tasks(
    tool_context: ToolContext,
    status: str = "open",
) -> dict[str, Any]:
    """View tasks stored in SQLite and update the task snapshot in session state."""

    tasks = get_tasks_db(status=status)
    tool_context.state["tasks"] = tasks
    return {
        "status": "success",
        "filter": status,
        "count": len(tasks),
        "tasks": tasks,
    }

