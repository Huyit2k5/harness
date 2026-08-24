"""SQLite database for persistent session and event storage."""

import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "harness.db"


def init_db() -> None:
    """Initialize SQLite database with sessions and events tables."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                cwd TEXT,
                permission_mode TEXT,
                model TEXT,
                max_budget_usd REAL,
                created_at REAL,
                closed_at REAL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                event_json TEXT,
                created_at REAL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)
        conn.commit()


def insert_session(session_id: str, cwd: str, permission_mode: str, model: str, max_budget_usd: float, created_at: float) -> None:
    """Insert a new session record."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT OR IGNORE INTO sessions (id, cwd, permission_mode, model, max_budget_usd, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, cwd, permission_mode, model, max_budget_usd, created_at))
        conn.commit()


def mark_session_closed(session_id: str, closed_at: float) -> None:
    """Mark a session as closed (set closed_at timestamp)."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE sessions SET closed_at = ? WHERE id = ?", (closed_at, session_id))
        conn.commit()


def append_event(session_id: str, event: dict, created_at: float) -> None:
    """Append an event to a session's history."""
    event_json = json.dumps(event)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO events (session_id, event_json, created_at)
            VALUES (?, ?, ?)
        """, (session_id, event_json, created_at))
        conn.commit()


def get_session_history(session_id: str) -> list[dict]:
    """Retrieve all events for a session from database."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            SELECT event_json FROM events WHERE session_id = ? ORDER BY created_at ASC
        """, (session_id,))
        return [json.loads(row[0]) for row in cursor.fetchall()]


def list_all_sessions() -> list[dict]:
    """Retrieve all sessions from database."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            SELECT id, cwd, permission_mode, model, max_budget_usd, created_at, closed_at
            FROM sessions ORDER BY created_at DESC
        """)
        return [
            {
                "id": row[0],
                "cwd": row[1],
                "permission_mode": row[2],
                "model": row[3],
                "max_budget_usd": row[4],
                "created_at": row[5],
                "closed_at": row[6],
            }
            for row in cursor.fetchall()
        ]


def clear_session_events(session_id: str) -> None:
    """Delete all events for a session (used for reset)."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM events WHERE session_id = ?", (session_id,))
        conn.commit()


def update_session_meta(session_id: str, permission_mode: str = None, model: str = None) -> None:
    """Update session metadata (for flexible settings)."""
    with sqlite3.connect(DB_PATH) as conn:
        if permission_mode is not None:
            conn.execute("UPDATE sessions SET permission_mode = ? WHERE id = ?", (permission_mode, session_id))
        if model is not None:
            conn.execute("UPDATE sessions SET model = ? WHERE id = ?", (model, session_id))
        conn.commit()
