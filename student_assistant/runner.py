"""Local CLI runner with sessions and streaming output."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import AsyncIterator

from dotenv import load_dotenv
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from student_assistant.agent import root_agent
    from student_assistant.db import initialize_db
else:
    from .agent import root_agent
    from .db import initialize_db


load_dotenv(Path(__file__).with_name(".env"))

APP_NAME = os.getenv("STUDENT_ASSISTANT_APP_NAME", "student_assistant")
DEFAULT_USER_ID = os.getenv("STUDENT_ASSISTANT_USER_ID", "student")
DEFAULT_SESSION_ID = os.getenv("STUDENT_ASSISTANT_SESSION_ID", "default")

INITIAL_STATE = {
    "current_subject": "",
    "tasks": [],
    "last_query": "",
    "tool_activity_log": [],
}


def _event_text(event: object) -> str:
    content = getattr(event, "content", None)
    parts = getattr(content, "parts", None) or []
    return "".join((getattr(part, "text", None) or "") for part in parts)


class StudentAssistantRuntime:
    """Small wrapper around ADK Runner and InMemorySessionService."""

    def __init__(self, app_name: str = APP_NAME) -> None:
        initialize_db()
        self.app_name = app_name
        self.session_service = InMemorySessionService()
        self.runner = Runner(
            agent=root_agent,
            app_name=app_name,
            session_service=self.session_service,
        )

    async def ensure_session(
        self,
        user_id: str = DEFAULT_USER_ID,
        session_id: str = DEFAULT_SESSION_ID,
    ) -> None:
        existing_session = await self.session_service.get_session(
            app_name=self.app_name,
            user_id=user_id,
            session_id=session_id,
        )
        if existing_session is None:
            await self.session_service.create_session(
                app_name=self.app_name,
                user_id=user_id,
                session_id=session_id,
                state=dict(INITIAL_STATE),
            )

    async def ask(
        self,
        message: str,
        user_id: str = DEFAULT_USER_ID,
        session_id: str = DEFAULT_SESSION_ID,
    ) -> str:
        """Run one non-streaming turn and return the final model response text."""

        await self.ensure_session(user_id=user_id, session_id=session_id)
        content = types.Content(role="user", parts=[types.Part(text=message)])
        final_response = ""

        async for event in self.runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=content,
            state_delta={"last_query": message},
            run_config=RunConfig(streaming_mode=StreamingMode.NONE),
        ):
            if event.is_final_response():
                final_response = _event_text(event)

        return final_response

    async def stream(
        self,
        message: str,
        user_id: str = DEFAULT_USER_ID,
        session_id: str = DEFAULT_SESSION_ID,
    ) -> AsyncIterator[str]:
        """Stream text chunks from ADK using SSE streaming mode."""

        await self.ensure_session(user_id=user_id, session_id=session_id)
        content = types.Content(role="user", parts=[types.Part(text=message)])
        emitted = False

        async for event in self.runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=content,
            state_delta={"last_query": message},
            run_config=RunConfig(streaming_mode=StreamingMode.SSE),
        ):
            text = _event_text(event)
            if not text:
                continue
            if getattr(event, "partial", False):
                emitted = True
                yield text
            elif event.is_final_response() and not emitted:
                yield text


async def _repl() -> None:
    runtime = StudentAssistantRuntime()
    print("Student Assistant is ready. Type 'exit' to quit.")

    while True:
        message = input("\nYou: ").strip()
        if message.lower() in {"exit", "quit"}:
            break
        if not message:
            continue

        print("Assistant: ", end="", flush=True)
        async for chunk in runtime.stream(message):
            print(chunk, end="", flush=True)
        print()


if __name__ == "__main__":
    asyncio.run(_repl())

