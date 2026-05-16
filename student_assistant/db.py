"""SQLite persistence for student tasks."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any


def get_default_db_path() -> Path:
    """Return the configured task database path."""

    configured = os.getenv("STUDENT_ASSISTANT_DB_PATH")
    if configured:
        return Path(configured)
    return Path(__file__).with_name("tasks.db")


def _connect(db_path: str | os.PathLike[str] | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else get_default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_db(db_path: str | os.PathLike[str] | None = None) -> None:
    """Create the tasks table if it does not already exist."""

    with _connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def _row_to_task(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "due_date": row["due_date"],
        "priority": row["priority"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


def add_task_db(
    title: str,
    due_date: str = "",
    priority: str = "medium",
    db_path: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Insert a task and return the persisted task record."""

    initialize_db(db_path)
    normalized_priority = priority.strip().lower() or "medium"
    if normalized_priority not in {"low", "medium", "high"}:
        normalized_priority = "medium"

    with _connect(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO tasks (title, due_date, priority, status)
            VALUES (?, ?, ?, 'open')
            """,
            (title.strip(), due_date.strip(), normalized_priority),
        )
        row = connection.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return _row_to_task(row)


def get_tasks_db(
    status: str = "open",
    db_path: str | os.PathLike[str] | None = None,
) -> list[dict[str, Any]]:
    """Return tasks, optionally filtered by status."""

    initialize_db(db_path)
    normalized_status = status.strip().lower()

    with _connect(db_path) as connection:
        if normalized_status in {"", "all", "*"}:
            rows = connection.execute(
                "SELECT * FROM tasks ORDER BY id DESC",
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM tasks WHERE status = ? ORDER BY id DESC",
                (normalized_status,),
            ).fetchall()
    return [_row_to_task(row) for row in rows]

