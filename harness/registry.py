"""Registry of configurable harness components — hooks, agents, MCP servers."""

from .agents import AGENTS

HOOK_DEFS = {
    "guard_dangerous_bash": {
        "event": "PreToolUse",
        "matcher": "Bash",
        "description": "Chặn lệnh Bash nguy hiểm (rm -rf, git push --force, ...)",
    },
    "protect_sensitive_files": {
        "event": "PreToolUse",
        "matcher": "Write|Edit",
        "description": "Chặn ghi vào .env và các đường dẫn trong .git",
    },
    "log_tool_use": {
        "event": "PostToolUse",
        "matcher": None,
        "description": "Ghi log mọi lần gọi tool",
    },
    "guard_prompt_injection": {
        "event": "UserPromptSubmit",
        "matcher": None,
        "description": "Chặn prompt có dấu hiệu prompt injection/jailbreak",
    },
    "log_tool_failure": {
        "event": "PostToolUseFailure",
        "matcher": None,
        "description": "Ghi log khi một tool call thất bại",
    },
    "log_lifecycle_events": {
        "event": "Stop, SubagentStart, SubagentStop, PreCompact, Notification",
        "matcher": None,
        "description": "Ghi log vòng đời: dừng trả lời, subagent bắt đầu/kết thúc, compact, notification",
    },
}

AGENT_DEFS = {
    name: {
        "description": agent.description,
        "tools": agent.tools,
    }
    for name, agent in AGENTS.items()
}

MCP_DEFS = {
    "filesystem": {
        "description": "Quyền đọc/ghi thư mục dự án qua MCP",
    }
}
