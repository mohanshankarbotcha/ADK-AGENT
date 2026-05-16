# ADK Student Assistant

This project implements the PRD from `ADK_Student_Assistant_PRD.docx`: a Google ADK Student Assistant with a manager agent, specialist sub-agents, tools, session state, safety callbacks, streaming, SQLite task persistence, tests, and ADK Web support.

## Project Structure

```text
student_assistant/
  __init__.py
  agent.py
  study_agent.py
  task_agent.py
  utility_agent.py
  tools.py
  db.py
  callbacks.py
  runner.py
  .env
  .env.example
requirements.txt
tests/
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Update `student_assistant/.env` with your Gemini API key:

```text
GOOGLE_API_KEY=your_real_key_here
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_ADK_MODEL=gemini-flash-latest
```

## Run With ADK Web

From the repository root:

```powershell
adk web --port 8000
```

Open the browser UI, select `student_assistant`, and chat with the agent.

## Deploy On Render

This repo includes `render.yaml` and `render_app.py` for Render deployment.
The wrapper binds to `0.0.0.0` and reads Render's dynamic `PORT` environment
variable. It also exposes `GET /` and `HEAD /` as health checks returning a
running status, plus `GET /health`, while keeping ADK Web available at
`/dev-ui/`.

Render settings:

```bash
Build Command: pip install -r requirements.txt
Start Command: uvicorn render_app:app --host 0.0.0.0 --port $PORT
```

Required environment variable:

```text
GOOGLE_API_KEY=your_real_key_here
```

## Run From The CLI

```powershell
python -m student_assistant.runner
```

The CLI uses `InMemorySessionService`, initializes session state, and streams incremental response chunks when the selected model supports streaming.

## Tests

```powershell
pytest
```

The tests cover deterministic code paths: safe arithmetic, SQLite persistence, callbacks, and agent wiring. They do not call Gemini.

## Example Prompts

- "Give me a study tip for math exam prep."
- "Add a high priority task to finish my chemistry lab report by Friday."
- "Show my open tasks."
- "What time is it in Asia/Kolkata?"
- "Calculate (18 + 24) / 3."
- "Help me make a 3-day revision plan for history."

## Implemented PRD Phases

- Multi-tool agent: `get_current_time`, `calculate`, `study_tip`, `add_task`, `view_tasks`
- Agent team: manager agent delegates to study, task, and utility sub-agents
- Session management: `InMemorySessionService` with `current_subject`, `tasks`, `last_query`
- Safety callbacks: blocks prompt-injection/destructive requests and logs tool activity
- Streaming: `runner.py` uses `RunConfig(streaming_mode=StreamingMode.SSE)`
- SQLite persistence: `initialize_db`, `add_task_db`, `get_tasks_db`
- Runner: reusable `StudentAssistantRuntime` plus CLI REPL
- ADK Web: package exposes `root_agent` through `student_assistant/agent.py`
