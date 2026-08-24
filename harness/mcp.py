"""MCP server configuration for the harness."""


def build_mcp_servers(cwd: str) -> dict:
    return {
        "filesystem": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", cwd],
        }
    }
