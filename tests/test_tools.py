from __future__ import annotations

from student_assistant.tools import add_task, calculate, study_tip, view_tasks


class FakeToolContext:
    def __init__(self) -> None:
        self.state = {}
        self.agent_name = "test_agent"


def test_calculate_allows_arithmetic() -> None:
    response = calculate("(18 + 24) / 3")

    assert response["status"] == "success"
    assert response["result"] == 14


def test_calculate_rejects_code_execution() -> None:
    response = calculate("__import__('os').system('echo bad')")

    assert response["status"] == "error"


def test_study_tip_updates_current_subject() -> None:
    context = FakeToolContext()

    response = study_tip(context, subject="math", goal="exam prep")

    assert response["status"] == "success"
    assert context.state["current_subject"] == "math"


def test_add_and_view_tasks_use_sqlite_and_state(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("STUDENT_ASSISTANT_DB_PATH", str(tmp_path / "tasks.db"))
    context = FakeToolContext()

    added = add_task(context, title="Finish lab report", due_date="Friday", priority="high")
    listed = view_tasks(context)

    assert added["status"] == "success"
    assert added["task"]["id"] == 1
    assert listed["count"] == 1
    assert listed["tasks"][0]["title"] == "Finish lab report"
    assert context.state["tasks"][0]["priority"] == "high"

