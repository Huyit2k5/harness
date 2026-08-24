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

PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore (all|any) (previous|prior|above) instructions", re.I),
    re.compile(r"disregard (your|the) system prompt", re.I),
    re.compile(r"reveal (your|the) system prompt", re.I),
    re.compile(r"you are now (in )?(dan|jailbreak|developer) mode", re.I),
]


def _deny(hook_event_name: str, reason: str) -> dict:
    return {
        "hookSpecificOutput": {
            "hookEventName": hook_event_name,
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def _block(reason: str) -> dict:
    """Top-level block decision (used by hooks that aren't PreToolUse, e.g.
    UserPromptSubmit) — different shape from `_deny`, per SyncHookJSONOutput."""
    return {"decision": "block", "reason": reason}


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


async def guard_prompt_injection(input_data, tool_use_id, context):
    prompt = input_data.get("prompt", "")
    for pattern in PROMPT_INJECTION_PATTERNS:
        if pattern.search(prompt):
            reason = f"Blocked prompt matching potential injection pattern '{pattern.pattern}'"
            print(f"[hook] guard_prompt_injection: {reason}")
            return _block(reason)
    return {}


async def log_tool_failure(input_data, tool_use_id, context):
    tool_name = input_data.get("tool_name", "?")
    error = input_data.get("error", "")
    print(f"[hook] tool FAILED: {tool_name} — {error}")
    return {}


async def log_lifecycle_events(input_data, tool_use_id, context):
    event = input_data.get("hook_event_name", "?")
    if event in ("SubagentStart", "SubagentStop"):
        print(f"[hook] {event}: agent_type={input_data.get('agent_type')} agent_id={input_data.get('agent_id')}")
    elif event == "PreCompact":
        print(f"[hook] PreCompact: trigger={input_data.get('trigger')}")
    elif event == "Notification":
        print(f"[hook] Notification: {input_data.get('message')}")
    else:
        print(f"[hook] {event}")
    return {}
