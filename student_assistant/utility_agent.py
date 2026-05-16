"""Utility ADK agent for deterministic helper tools."""

from __future__ import annotations

import os

from google.adk.agents import Agent

from .callbacks import after_tool_callback, before_model_callback
from .tools import calculate, get_current_time


MODEL = os.getenv("GOOGLE_ADK_MODEL", "gemini-flash-latest")

utility_agent = Agent(
    name="utility_agent",
    model=MODEL,
    description="Handles time lookup and safe arithmetic calculations.",
    instruction=(
        "You are the Utility Agent for a student assistant. Use get_current_time for time/date "
        "questions and calculate for arithmetic. For calculations, do not do mental math when the "
        "calculate tool can give an exact deterministic result."
    ),
    tools=[get_current_time, calculate],
    before_model_callback=before_model_callback,
    after_tool_callback=after_tool_callback,
    output_key="last_utility_response",
)

