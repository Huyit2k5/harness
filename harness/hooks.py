"""Hook callbacks that guard risky tool calls and log activity."""

import re

DANGEROUS_BASH_PATTERNS = [
    re.compile(r"\brm\s+-rf\b"),
    re.compile(r"\bgit\s+push\s+--force\b"),
    re.compile(r"\bgit\s+reset\s+--hard\b"),
    re.compile(r"\bdd\s+if="),
    re.compile(r"\bmkfs\b"),
]

SENSITIVE_FILENAMES = {".env"}
SENSITIVE_PATH_PARTS = {".git"}


def _deny(hook_event_name: str, reason: str) -> dict:
    return {
        "hookSpecificOutput": {
            "hookEventName": hook_event_name,
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


async def guard_dangerous_bash(input_data, tool_use_id, context):
    command = input_data["tool_input"].get("command", "")
    for pattern in DANGEROUS_BASH_PATTERNS:
        if pattern.search(command):
            return _deny(
                input_data["hook_event_name"],
                f"Blocked dangerous command matching '{pattern.pattern}'",
            )
    return {}


async def protect_sensitive_files(input_data, tool_use_id, context):
    file_path = input_data["tool_input"].get("file_path", "")
    parts = re.split(r"[/\\]", file_path)
    file_name = parts[-1] if parts else ""

    if file_name in SENSITIVE_FILENAMES:
        return _deny(
            input_data["hook_event_name"],
            f"Cannot modify sensitive file '{file_name}'",
        )
    if any(part in SENSITIVE_PATH_PARTS for part in parts):
        return _deny(
            input_data["hook_event_name"],
            "Cannot modify files inside .git",
        )
    return {}


async def log_tool_use(input_data, tool_use_id, context):
    tool_name = input_data.get("tool_name", "?")
    print(f"[hook] tool used: {tool_name}")
    return {}
