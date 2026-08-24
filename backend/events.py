"""Convert Claude Agent SDK messages into JSON-serializable event dicts."""

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
)


def message_to_events(message) -> list[dict]:
    events: list[dict] = []

    if isinstance(message, SystemMessage) and message.subtype == "init":
        for server in message.data.get("mcp_servers", []):
            if server.get("status") in ("failed", "needs-auth"):
                events.append(
                    {
                        "type": "mcp_warning",
                        "server": server.get("name"),
                        "status": server.get("status"),
                    }
                )

    elif isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, TextBlock):
                events.append({"type": "text", "text": block.text})
            elif isinstance(block, ToolUseBlock):
                if block.name in ("Agent", "Task"):
                    events.append(
                        {
                            "type": "subagent",
                            "name": block.input.get("subagent_type", "?"),
                        }
                    )
                else:
                    events.append(
                        {
                            "type": "tool_use",
                            "name": block.name,
                            "input": dict(list(block.input.items())[:3]),
                        }
                    )

    elif isinstance(message, ResultMessage):
        # Extract token counts from model_usage
        model_usage = getattr(message, "model_usage", {}) or {}
        total_input = 0
        total_output = 0
        total_cache_read = 0
        total_cache_creation = 0
        context_window = 128000  # default

        for model_name, usage in model_usage.items():
            total_input += usage.get("inputTokens", 0)
            total_output += usage.get("outputTokens", 0)
            total_cache_read += usage.get("cacheReadInputTokens", 0)
            total_cache_creation += usage.get("cacheCreationInputTokens", 0)
            if "contextWindow" in usage:
                context_window = usage["contextWindow"]

        events.append(
            {
                "type": "result",
                "subtype": message.subtype,
                "cost_usd": getattr(message, "total_cost_usd", 0) or 0,
                "tokens": {
                    "input": total_input,
                    "output": total_output,
                    "cache_read": total_cache_read,
                    "cache_creation": total_cache_creation,
                    "context_window": context_window,
                    "context_used": total_input + total_cache_read + total_cache_creation + total_output,
                },
            }
        )

    return events
