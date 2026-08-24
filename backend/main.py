"""FastAPI app exposing the harness over WebSocket and REST API."""

import asyncio
import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from harness.config_store import load_config, set_enabled
from harness.registry import AGENT_DEFS, HOOK_DEFS, MCP_DEFS
from harness import db
from .events import message_to_events
from .session_manager import close_session, create_session, get_session, list_sessions, reconnect_client

load_dotenv()

app = FastAPI(title="harness")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Initialize database on startup
db.init_db()


def _accumulate_result(session, event: dict) -> None:
    """Accumulate token/cost totals from a `result` event into session state,
    and annotate the event with running totals. Shared by chat streaming and /compact."""
    tokens = event.get("tokens", {})
    session.token_totals["input"] += tokens.get("input", 0)
    session.token_totals["output"] += tokens.get("output", 0)
    session.token_totals["cache_read"] += tokens.get("cache_read", 0)
    session.token_totals["cache_creation"] += tokens.get("cache_creation", 0)
    event["total_tokens"] = dict(session.token_totals)

    cost = event.get("cost_usd", 0)
    session.total_cost_usd += cost
    event["session_total_cost_usd"] = session.total_cost_usd

    if session.total_cost_usd > session.max_budget_usd:
        event["subtype"] = "error_max_budget_usd"


# REST Models
class CreateSessionRequest(BaseModel):
    cwd: str
    permission_mode: str = "acceptEdits"
    model: str = "sonnet"
    max_budget_usd: float = 2.0


class ToggleConfigRequest(BaseModel):
    enabled: bool


# REST Endpoints
@app.get("/sessions")
async def get_sessions():
    return {"sessions": list_sessions()}


@app.post("/sessions")
async def post_session(req: CreateSessionRequest):
    session = await create_session(req.cwd, req.permission_mode, req.model, req.max_budget_usd)
    return {
        "id": session.id,
        "cwd": session.cwd,
        "permission_mode": session.permission_mode,
        "model": session.model,
        "max_budget_usd": session.max_budget_usd,
        "created_at": session.created_at,
    }


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    await close_session(session_id)
    return {"ok": True}


@app.get("/sessions/{session_id}/history")
async def get_session_history(session_id: str):
    history = db.get_session_history(session_id)
    return {"history": history}


@app.post("/sessions/{session_id}/reset")
async def reset_session_endpoint(session_id: str):
    session = get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    await reconnect_client(session)

    # Reset session in memory
    session.history = []
    session.token_totals = {"input": 0, "output": 0, "cache_read": 0, "cache_creation": 0}
    session.total_cost_usd = 0.0

    # Clear events from database
    db.clear_session_events(session_id)

    return {
        "id": session.id,
        "cwd": session.cwd,
        "permission_mode": session.permission_mode,
        "model": session.model,
        "created_at": session.created_at,
    }


@app.post("/sessions/{session_id}/compact")
async def compact_session_endpoint(session_id: str):
    session = get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    # 1. Ask the current (still full-context) client to summarize the conversation
    summary_prompt = (
        "Tóm tắt ngắn gọn (bullet points) những gì đã làm, quyết định quan trọng, "
        "và trạng thái hiện tại của công việc trong hội thoại này, để tiếp tục làm "
        "việc mà không cần đọc lại toàn bộ lịch sử. Không dùng tool, chỉ trả lời bằng text."
    )
    await session.client.query(summary_prompt)
    summary_parts: list[str] = []
    async for message in session.client.receive_response():
        for event in message_to_events(message):
            if event.get("type") == "text":
                summary_parts.append(event["text"])
            elif event.get("type") == "result":
                _accumulate_result(session, event)
    summary = "\n".join(summary_parts).strip() or "(không có nội dung tóm tắt)"

    # 2. Reconnect with a clean client (drops the old, now-summarized history)
    await reconnect_client(session)

    # 3. Seed the new client with the summary so Claude keeps continuity
    await session.client.query(
        f"[Tóm tắt ngữ cảnh trước đó]\n{summary}\n\nHãy tiếp tục hỗ trợ dựa trên bối cảnh trên."
    )
    async for message in session.client.receive_response():
        for event in message_to_events(message):
            if event.get("type") == "result":
                _accumulate_result(session, event)

    # 4. Replace history (RAM + DB) with a single compact marker event
    compact_event = {"type": "compact", "summary": summary}
    session.history = [compact_event]
    session.token_totals = {"input": 0, "output": 0, "cache_read": 0, "cache_creation": 0}
    db.clear_session_events(session_id)
    db.append_event(session_id, compact_event, time.time())

    return {"id": session.id, "summary": summary}


class UpdateSessionRequest(BaseModel):
    permission_mode: str = None
    model: str = None


@app.patch("/sessions/{session_id}")
async def update_session(session_id: str, req: UpdateSessionRequest):
    session = get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    if req.permission_mode:
        await session.client.set_permission_mode(req.permission_mode)
        session.permission_mode = req.permission_mode
        db.update_session_meta(session_id, permission_mode=req.permission_mode)

    if req.model:
        await session.client.set_model(req.model)
        session.model = req.model
        db.update_session_meta(session_id, model=req.model)

    return {
        "id": session.id,
        "cwd": session.cwd,
        "permission_mode": session.permission_mode,
        "model": session.model,
        "created_at": session.created_at,
    }


@app.get("/config")
async def get_config():
    config = load_config()
    return {
        "hooks": {name: {**HOOK_DEFS[name], "enabled": config["hooks"].get(name, True)} for name in HOOK_DEFS},
        "agents": {name: {**AGENT_DEFS[name], "enabled": config["agents"].get(name, True)} for name in AGENT_DEFS},
        "mcp": {name: {**MCP_DEFS[name], "enabled": config["mcp"].get(name, True)} for name in MCP_DEFS},
    }


@app.post("/config/{category}/{name}/toggle")
async def toggle_config(category: str, name: str, req: ToggleConfigRequest):
    config = set_enabled(category, name, req.enabled)
    return {"ok": True, "config": config}


# WebSocket Endpoint
@app.websocket("/ws/{session_id}")
async def ws_endpoint(websocket: WebSocket, session_id: str) -> None:
    session = get_session(session_id)
    if session is None:
        # Check if it exists in database (inactive session)
        history = db.get_session_history(session_id)
        if history or len(history) >= 0:  # Session exists in DB
            await websocket.close(code=4000, reason="Session inactive - use GET /sessions/{id}/history to view")
        else:
            await websocket.close(code=1008, reason="Session not found")
        return

    await websocket.accept()

    # Replay history
    for event in session.history:
        await websocket.send_json(event)

    inbox: asyncio.Queue[dict] = asyncio.Queue()
    state = {"streaming": False}

    async def receiver() -> None:
        try:
            while True:
                data = await websocket.receive_json()
                await inbox.put(data)
        except WebSocketDisconnect:
            await inbox.put({"type": "__disconnect__"})

    async def handle_prompt(text: str) -> None:
        state["streaming"] = True
        try:
            await session.client.query(text)
            async for message in session.client.receive_response():
                for event in message_to_events(message):
                    if event.get("type") == "result":
                        _accumulate_result(session, event)

                    session.history.append(event)
                    # Persist to database
                    db.append_event(session_id, event, time.time())
                    await websocket.send_json(event)
        finally:
            state["streaming"] = False

    receiver_task = asyncio.create_task(receiver())
    stream_task: asyncio.Task | None = None

    try:
        while True:
            item = await inbox.get()

            if item["type"] == "__disconnect__":
                break

            elif item["type"] == "prompt" and not state["streaming"]:
                stream_task = asyncio.create_task(handle_prompt(item["text"]))

            elif item["type"] == "interrupt" and state["streaming"]:
                await session.client.interrupt()
    finally:
        receiver_task.cancel()
        if stream_task is not None:
            stream_task.cancel()
