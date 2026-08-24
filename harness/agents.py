"""Subagent definitions used by the harness."""

from claude_agent_sdk import AgentDefinition

AGENTS: dict[str, AgentDefinition] = {
    "explorer": AgentDefinition(
        description=(
            "Read-only codebase exploration specialist. Use to locate files, "
            "search for symbols, or understand existing code before making changes."
        ),
        prompt=(
            "You are a codebase exploration specialist. Find and summarize relevant "
            "files, functions, and patterns. Never suggest edits directly; report "
            "findings back concisely with file paths."
        ),
        tools=["Read", "Grep", "Glob"],
    ),
    "coder": AgentDefinition(
        description=(
            "Implementation specialist. Use to write or modify code, run commands, "
            "and apply the changes a task requires."
        ),
        prompt=(
            "You are an implementation specialist. Make the requested code changes "
            "directly, following existing conventions in the codebase. Run commands "
            "as needed to verify your changes."
        ),
        tools=["Read", "Edit", "Write", "Grep", "Glob", "Bash"],
    ),
    "reviewer": AgentDefinition(
        description=(
            "Code review specialist. Use to review a diff or file for correctness, "
            "security, and maintainability issues without modifying anything."
        ),
        prompt=(
            "You are a code review specialist. Identify correctness bugs, security "
            "issues, and maintainability concerns. Do not modify files; report your "
            "findings."
        ),
        tools=["Read", "Grep", "Glob"],
    ),
}
