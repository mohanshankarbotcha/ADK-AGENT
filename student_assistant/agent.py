"""Root ADK agent definition for `adk web` and `adk run`."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent

load_dotenv(Path(__file__).with_name(".env"))

from .callbacks import after_tool_callback, before_model_callback
from .study_agent import study_agent
from .task_agent import task_agent
from .utility_agent import utility_agent


MODEL = os.getenv("GOOGLE_ADK_MODEL", "gemini-flash-latest")

root_agent = Agent(
    name="manager_agent",
    model=MODEL,
    description="Routes student questions to study, task, and utility specialist agents.",
    instruction=(
        "You are the Manager Agent for a Student Assistant. Decide which specialist should handle "
        "each request. Delegate study strategy and subject-learning requests to study_agent. "
        "Delegate homework, assignment, deadline, and task-list requests to task_agent. Delegate "
        "time and arithmetic requests to utility_agent. Keep responses friendly, concise, and useful "
        "for a student. Maintain continuity using session state such as current_subject, tasks, and last_query."
    ),
    sub_agents=[study_agent, task_agent, utility_agent],
    before_model_callback=before_model_callback,
    after_tool_callback=after_tool_callback,
    output_key="last_manager_response",
)

