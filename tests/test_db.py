from __future__ import annotations

from student_assistant.db import add_task_db, get_tasks_db, initialize_db


def test_task_database_round_trip(tmp_path) -> None:
    db_path = tmp_path / "tasks.db"

    initialize_db(db_path)
    task = add_task_db("Read chapter 4", due_date="2026-05-20", priority="low", db_path=db_path)
    tasks = get_tasks_db(db_path=db_path)

    assert task["id"] == 1
    assert tasks == [task]


def test_task_database_can_list_all_statuses(tmp_path) -> None:
    db_path = tmp_path / "tasks.db"

    add_task_db("Practice algebra", db_path=db_path)
    tasks = get_tasks_db(status="all", db_path=db_path)

    assert len(tasks) == 1
    assert tasks[0]["status"] == "open"

