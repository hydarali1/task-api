"""All SQLite code lives here, so the endpoints never touch SQL."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone


@contextmanager
def connect():
    """Open a connection, save on success, undo on error, always close."""
    conn = sqlite3.connect(os.getenv("DATABASE_PATH", "tasks.db"))
    conn.row_factory = sqlite3.Row  # lets us read columns by name
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                completed INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )


def ping() -> None:
    """Raises sqlite3.Error if the tasks table cannot be read."""
    with connect() as conn:
        conn.execute("SELECT 1 FROM tasks LIMIT 1")


def list_tasks() -> list[dict]:
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM tasks ORDER BY id")]


def get_task(task_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None


def create_task(title: str, description: str) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    # The ? placeholders keep user input separate from SQL (no SQL injection).
    with connect() as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, description, completed, created_at) "
            "VALUES (?, ?, 0, ?)",
            (title, description, created_at),
        )
    return get_task(cursor.lastrowid)


def update_task(task_id: int, title: str, description: str, completed: bool) -> dict | None:
    with connect() as conn:
        conn.execute(
            "UPDATE tasks SET title = ?, description = ?, completed = ? WHERE id = ?",
            (title, description, int(completed), task_id),
        )
    return get_task(task_id)


def delete_task(task_id: int) -> bool:
    with connect() as conn:
        return conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,)).rowcount > 0
