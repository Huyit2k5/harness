"""Builds ClaudeAgentOptions for the harness."""

import os
import shutil

from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

from .agents import AGENTS
from .config_store import load_config
from . import hooks as hooks_module
from .mcp import build_mcp_servers

# On Windows, npm installs a .CMD wrapper that the SDK refuses to spawn for
# security reasons. Prefer the native claude.exe installed by
# https://claude.ai/install.ps1 if it's present, even when it's not on PATH.
_NATIVE_CLI_CANDIDATE = os.path.expanduser(r"~\.local\bin\claude.exe")


def _resolve_cli_path() -> str | None:
    if os.path.exists(_NATIVE_CLI_CANDIDATE):
        return _NATIVE_CLI_CANDIDATE
    found = shutil.which("claude.exe")
    return found

SYSTEM_PROMPT = (
    "You are a careful coding agent. Prefer reading and understanding code before "
    "editing it. Explain non-obvious changes briefly."
)

BASE_ALLOWED_TOOLS = [
    "Read",
    "Edit",
    "Write",
    "Bash",
    "Grep",
    "Glob",
    "Agent",
    "mcp__filesystem__*",
]


def build_options(
    cwd: str,
    permission_mode: str = "acceptEdits",
    model: str = "sonnet",
    max_turns: int = 50,
    max_budget_usd: float = 2.0,
) -> ClaudeAgentOptions:
    config = load_config()

    # Build hooks based on config
    hooks_dict = {}
    if config["hooks"].get("guard_dangerous_bash", True):
        hooks_dict.setdefault("PreToolUse", []).append(
            HookMatcher(matcher="Bash", hooks=[hooks_module.guard_dangerous_bash])
        )
    if config["hooks"].get("protect_sensitive_files", True):
        hooks_dict.setdefault("PreToolUse", []).append(
            HookMatcher(matcher="Write|Edit", hooks=[hooks_module.protect_sensitive_files])
        )
    if config["hooks"].get("log_tool_use", True):
        hooks_dict.setdefault("PostToolUse", []).append(
            HookMatcher(hooks=[hooks_module.log_tool_use])
        )
    if config["hooks"].get("guard_prompt_injection", True):
        hooks_dict.setdefault("UserPromptSubmit", []).append(
            HookMatcher(hooks=[hooks_module.guard_prompt_injection])
        )
    if config["hooks"].get("log_tool_failure", True):
        hooks_dict.setdefault("PostToolUseFailure", []).append(
            HookMatcher(hooks=[hooks_module.log_tool_failure])
        )
    if config["hooks"].get("log_lifecycle_events", True):
        for event_name in ("Stop", "SubagentStart", "SubagentStop", "PreCompact", "Notification"):
            hooks_dict.setdefault(event_name, []).append(
                HookMatcher(hooks=[hooks_module.log_lifecycle_events])
            )

    # Filter agents based on config
    filtered_agents = {
        name: agent
        for name, agent in AGENTS.items()
        if config["agents"].get(name, True)
    }

    # Filter MCP servers based on config
    all_mcp = build_mcp_servers(cwd)
    filtered_mcp = {
        name: mcp_config for name, mcp_config in all_mcp.items()
        if config.get("mcp", {}).get(name, True)
    } if all_mcp else {}

    return ClaudeAgentOptions(
        cwd=cwd,
        cli_path=_resolve_cli_path(),
        system_prompt=SYSTEM_PROMPT,
        model=model,
        permission_mode=permission_mode,
        allowed_tools=BASE_ALLOWED_TOOLS,
        hooks=hooks_dict,
        agents=filtered_agents,
        mcp_servers=filtered_mcp,
        max_turns=max_turns,
        max_budget_usd=max_budget_usd,
        env={
            "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "2",
            "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "5",
        },
    )
