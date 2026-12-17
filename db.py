"""SQLite schema and persistence helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().with_name("resolvehub.db")


class DatabaseError(RuntimeError):
    """Raised when a database operation cannot be completed safely."""


DEPARTMENTS = (
    (
        "IT Support",
        "IT",
        "Handles campus computer, software, account-access, and learning-network issues.",
    ),
    (
        "Electrical Maintenance",
        "Electrical",
        "Handles classroom and shared-facility electrical faults.",
    ),
    (
        "Plumbing",
        "Plumbing",
        "Handles water supply, drainage, and plumbing faults in shared facilities.",
    ),
    (
        "Housekeeping",
        "Housekeeping",
        "Handles routine cleaning and cleanliness requests in shared campus spaces.",
    ),
    (
        "Academic Office",
        "Academic",
        "Handles course, enrollment, and academic-process questions.",
    ),
    (
        "General Administration",
        "General",
        "Handles general campus support; uncertain categories require manual review.",
    ),
)

_CREATE_TABLE_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        supported_categories TEXT NOT NULL,
        description TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_text TEXT NOT NULL,
        category TEXT NOT NULL,
        assigned_department TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Submitted',
        assignment_reason TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
)


@contextmanager
def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Open a transactional connection with foreign-key enforcement enabled."""
    connection: sqlite3.Connection | None = None
    try:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(path))
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
    except (OSError, sqlite3.Error):
        if connection is not None:
            connection.close()
        raise DatabaseError("Unable to open the ResolveHub database.") from None

    try:
        with connection:
            yield connection
    except sqlite3.Error:
        raise DatabaseError("A ResolveHub database operation failed.") from None
    finally:
        connection.close()


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the schema and idempotently seed the configured departments."""
    with get_connection(db_path) as connection:
        for statement in _CREATE_TABLE_STATEMENTS:
            connection.execute(statement)
        connection.executemany(
            """
            INSERT OR IGNORE INTO departments
                (name, supported_categories, description)
            VALUES (?, ?, ?)
            """,
            DEPARTMENTS,
        )


def save_complaint(
    complaint_text: str,
    category: str,
    assigned_department: str,
    assignment_reason: str,
    status: str = "Submitted",
    created_at: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Save a validated complaint and return its generated database ID."""
    if not isinstance(complaint_text, str) or not complaint_text.strip():
        raise ValueError("Complaint text must not be empty.")
    if len(complaint_text) > 1000:
        raise ValueError("Complaint text must be 1000 characters or fewer.")
    for field_name, value in (
        ("category", category),
        ("assigned department", assigned_department),
        ("assignment reason", assignment_reason),
        ("status", status),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name.capitalize()} must not be empty.")

    timestamp = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("Creation timestamp must not be empty.")

    with get_connection(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO complaints
                (complaint_text, category, assigned_department, status,
                 assignment_reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_text.strip(),
                category.strip(),
                assigned_department.strip(),
                status.strip(),
                assignment_reason.strip(),
                timestamp,
            ),
        )
        return int(cursor.lastrowid)


def list_complaints(
    department: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, object]]:
    """List complaints, optionally filtering by exact assigned department."""
    with get_connection(db_path) as connection:
        if department is None:
            rows = connection.execute(
                """
                SELECT id, complaint_text, category, assigned_department, status,
                       assignment_reason, created_at
                FROM complaints
                ORDER BY id DESC
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, complaint_text, category, assigned_department, status,
                       assignment_reason, created_at
                FROM complaints
                WHERE assigned_department = ?
                ORDER BY id DESC
                """,
                (department,),
            ).fetchall()
        return [dict(row) for row in rows]


def save_chat_message(
    session_id: str,
    role: str,
    content: str,
    created_at: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Persist a chat message and return its generated database ID."""
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("Session ID must not be empty.")
    if role not in ("user", "assistant"):
        raise ValueError("Chat role must be 'user' or 'assistant'.")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Chat content must not be empty.")
    timestamp = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("Creation timestamp must not be empty.")

    with get_connection(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (session_id.strip(), role, content, timestamp),
        )
        return int(cursor.lastrowid)


def list_chat_messages(
    session_id: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, object]]:
    """List messages for one session in insertion order."""
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("Session ID must not be empty.")

    with get_connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT id, session_id, role, content, created_at
            FROM chat_messages
            WHERE session_id = ?
            ORDER BY id
            """,
            (session_id.strip(),),
        ).fetchall()
        return [dict(row) for row in rows]
