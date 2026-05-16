"""Render entrypoint for the ADK Student Assistant.

The ADK CLI defaults to binding `adk web` on 127.0.0.1 and uses `/` as a UI
redirect. Render needs the web process to listen on 0.0.0.0:$PORT and benefits
from a simple root health endpoint, so this wrapper mounts the ADK FastAPI app
behind a parent FastAPI application.
"""

from __future__ import annotations

import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Response
from google.adk.cli.fast_api import get_fast_api_app


PROJECT_ROOT = Path(__file__).resolve().parent
AGENTS_DIR = str(PROJECT_ROOT)
DEFAULT_PORT = 8000

load_dotenv(PROJECT_ROOT / "student_assistant" / ".env")

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
os.environ.setdefault("GOOGLE_ADK_MODEL", "gemini-flash-latest")
os.environ.setdefault("STUDENT_ASSISTANT_DB_PATH", "/tmp/student_assistant_tasks.db")


def _get_port() -> int:
    raw_port = os.environ.get("PORT", str(DEFAULT_PORT))
    try:
        return int(raw_port)
    except ValueError as exc:
        raise RuntimeError(f"PORT must be an integer, got {raw_port!r}") from exc


def create_app() -> FastAPI:
    """Create the Render-compatible ASGI app."""

    app = FastAPI(title="ADK Student Assistant")

    @app.get("/")
    async def health() -> dict[str, str]:
        return {"status": "running"}

    @app.head("/")
    async def health_head() -> Response:
        return Response(status_code=200)

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "running"}

    adk_app = get_fast_api_app(
        agents_dir=AGENTS_DIR,
        session_service_uri=os.environ.get("ADK_SESSION_SERVICE_URI", "memory://"),
        artifact_service_uri=os.environ.get("ADK_ARTIFACT_SERVICE_URI", "memory://"),
        memory_service_uri=os.environ.get("ADK_MEMORY_SERVICE_URI", "memory://"),
        use_local_storage=False,
        web=True,
        host="0.0.0.0",
        port=_get_port(),
        allow_origins=["*"],
        reload_agents=False,
    )
    app.mount("/", adk_app)
    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=_get_port(),
        reload=False,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
