"""Entry point: run a single prompt through the harness and print the result."""

import argparse
import asyncio
import os

from dotenv import load_dotenv

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    query,
)

from .options import build_options


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a coding agent harness prompt.")
    parser.add_argument("prompt", help="The task to give the agent")
    parser.add_argument("--cwd", default=os.getcwd(), help="Working directory")
    parser.add_argument(
        "--permission-mode",
        default="acceptEdits",
        choices=["default", "acceptEdits", "plan", "dontAsk", "bypassPermissions"],
    )
    parser.add_argument("--model", default="sonnet")
    return parser.parse_args()


def render_message(message) -> None:
    if isinstance(message, SystemMessage) and message.subtype == "init":
        for server in message.data.get("mcp_servers", []):
            if server.get("status") in ("failed", "needs-auth"):
                print(f"[warn] MCP server '{server.get('name')}' status: {server.get('status')}")

    elif isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, TextBlock):
                print(block.text)
            elif isinstance(block, ToolUseBlock):
                if block.name in ("Agent", "Task"):
                    subagent = block.input.get("subagent_type", "?")
                    print(f"  -> subagent: {subagent}")
                else:
                    print(f"[tool] {block.name} {dict(list(block.input.items())[:3])}")

    elif isinstance(message, ResultMessage):
        print(f"\n[done] {message.subtype} - cost: ${getattr(message, 'total_cost_usd', 0):.4f}")


async def run(args: argparse.Namespace) -> None:
    options = build_options(
        cwd=args.cwd,
        permission_mode=args.permission_mode,
        model=args.model,
    )
    async for message in query(prompt=args.prompt, options=options):
        render_message(message)


def main() -> None:
    load_dotenv()
    args = parse_args()
    # No API key required here: if ANTHROPIC_API_KEY isn't set, the SDK falls
    # back to the Claude Code CLI's own login (run `claude` once to sign in).
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
