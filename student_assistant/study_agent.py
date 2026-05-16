"""Study-specialist ADK agent."""

from __future__ import annotations

import os

from google.adk.agents import Agent

from .callbacks import after_tool_callback, before_model_callback
from .tools import study_tip


MODEL = os.getenv("GOOGLE_ADK_MODEL", "gemini-flash-latest")

study_agent = Agent(
    name="study_agent",
    model=MODEL,
    description="Helps students choose study strategies, recall practice, and subject-specific next steps.",
    instruction=(
        "You are the Study Agent for a student assistant. Help with study plans, revision tactics, "
        "and subject-specific learning strategies. Use the study_tip tool when the student asks for "
        "a study method, exam preparation advice, or help with a subject. Keep advice concise and actionable."
    ),
    tools=[study_tip],
    before_model_callback=before_model_callback,
    after_tool_callback=after_tool_callback,
    output_key="last_study_response",
)

