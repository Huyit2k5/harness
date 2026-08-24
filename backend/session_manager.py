"""Manage ClaudeSDKClient sessions across multiple connections."""

import time
import uuid
from dataclasses import dataclass, field

from claude_agent_sdk import ClaudeSDKClient

from harness.options import build_options
from harness import db


@dataclass
class Session:
    id: str
    cwd: str
    permission_mode: str
    model: str
    client: ClaudeSDKClient
    history: list[dict]
    created_at: float
    max_budget_usd: float = 2.0
    active: bool = True
    token_totals: dict = field(default_factory=lambda: {"input": 0, "output": 0, "cache_read": 0, "cache_creation": 0})
    total_cost_usd: float = 0.0


SESSIONS: dict[str, Session] = {}


async def create_session(
    cwd: str,
    permission_mode: str = "acceptEdits",
    model: str = "sonnet",
    max_budget_usd: float = 2.0,
) -> Session:
    options = build_options(cwd=cwd, permission_mode=permission_mode, model=model, max_budget_usd=max_budget_usd)
    client = ClaudeSDKClient(options=options)
    await client.connect()

    session_id = str(uuid.uuid4())
    created_at = time.time()
    session = Session(
        id=session_id,
        cwd=cwd,
        permission_mode=permission_mode,
        model=model,
        client=client,
        history=[],
        created_at=created_at,
        max_budget_usd=max_budget_usd,
    )
    SESSIONS[session_id] = session
    db.insert_session(session_id, cwd, permission_mode, model, max_budget_usd, created_at)
    return session


def get_session(session_id: str) -> Session | None:
    return SESSIONS.get(session_id)


def list_sessions() -> list[dict]:
    # Get all active sessions from RAM
    active_sessions = [
        {
            "id": s.id,
            "cwd": s.cwd,
            "permission_mode": s.permission_mode,
            "model": s.model,
            "max_budget_usd": s.max_budget_usd,
            "created_at": s.created_at,
            "active": True,
        }
        for s in SESSIONS.values()
    ]

    # Try to get closed sessions from DB
    try:
        db_sessions = db.list_all_sessions()
        if db_sessions:
            # Add closed sessions (those in DB but not in RAM)
            closed_sessions = [
                {**s, "active": False}
                for s in db_sessions
                if s["id"] not in {sess["id"] for sess in SESSIONS.values()}
            ]
            return active_sessions + closed_sessions
    except Exception:
        # If DB fails, just return active sessions
        pass

    return active_sessions


async def close_session(session_id: str) -> None:
    session = SESSIONS.pop(session_id, None)
    if session is not None:
        await session.client.disconnect()
        db.mark_session_closed(session_id, time.time())


def reset_session(session_id: str) -> Session | None:
    """Reset a session: disconnect old client, create new one, clear history."""
    session = SESSIONS.get(session_id)
    if session is None:
        return None

    # Disconnect old client synchronously (can't use await here)
    # Note: This is a limitation - ideally we'd use async/await
    # For now we'll handle this in main.py with an async wrapper

    # Clear events from database
    db.clear_session_events(session_id)

    return session
