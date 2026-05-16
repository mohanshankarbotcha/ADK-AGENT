"""Task-management ADK agent."""

from __future__ import annotations

import os

from google.adk.agents import Agent

from .callbacks import after_tool_callback, before_model_callback
from .tools import add_task, view_tasks


MODEL = os.getenv("GOOGLE_ADK_MODEL", "gemini-flash-latest")

task_agent = Agent(
    name="task_agent",
    model=MODEL,
    description="Adds, lists, and summarizes study tasks backed by SQLite persistence.",
    instruction=(
        "You are the Task Agent for a student assistant. Use add_task whenever the student asks to "
        "remember homework, assignments, study blocks, deadlines, or reminders. Use view_tasks when "
        "the student asks what is pending or wants a task list. Mention task IDs when useful."
    ),
    tools=[add_task, view_tasks],
    before_model_callback=before_model_callback,
    after_tool_callback=after_tool_callback,
    output_key="last_task_response",
)

