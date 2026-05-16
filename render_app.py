"""Render-compatible FastAPI wrapper for the Google ADK Student Assistant."""

from __future__ import annotations

import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Response
from google.adk.cli.fast_api import get_fast_api_app


PROJECT_ROOT = Path(__file__).resolve().parent
AGENTS_DIR = str(PROJECT_ROOT)
PORT = int(os.environ.get("PORT", "8000"))

load_dotenv(PROJECT_ROOT / "student_assistant" / ".env")

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
os.environ.setdefault("GOOGLE_ADK_MODEL", "gemini-flash-latest")
os.environ.setdefault("STUDENT_ASSISTANT_DB_PATH", "/tmp/student_assistant_tasks.db")


def create_app() -> FastAPI:
    """Create the FastAPI app Render exposes over HTTP."""

    app = FastAPI(title="Student Assistant")

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "status": "running",
            "service": "Student Assistant",
        }

    @app.head("/")
    async def root_head() -> Response:
        return Response(status_code=200)

    @app.get("/health")
    async def health() -> dict[str, bool]:
        return {"ok": True}

    adk_app = get_fast_api_app(
        agents_dir=AGENTS_DIR,
        session_service_uri=os.environ.get("ADK_SESSION_SERVICE_URI", "memory://"),
        artifact_service_uri=os.environ.get("ADK_ARTIFACT_SERVICE_URI", "memory://"),
        memory_service_uri=os.environ.get("ADK_MEMORY_SERVICE_URI", "memory://"),
        use_local_storage=False,
        web=True,
        host="0.0.0.0",
        port=PORT,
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
        port=PORT,
        reload=False,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )

