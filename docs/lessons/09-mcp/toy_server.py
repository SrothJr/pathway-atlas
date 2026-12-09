"""Lesson 9 throwaway: the smallest MCP server. One tool, stdio transport, no project code.

Run via toy_client.py (the client starts this file as a subprocess and talks JSON-RPC over its stdin/stdout).
"""

from mcp.server.mcpserver import MCPServer

server = MCPServer("toy")


@server.tool()
def word_count(text: str) -> int:
    """Count the words in a piece of text."""
    return len(text.split())


if __name__ == "__main__":
    server.run("stdio")  # stdout is now the protocol channel: never print() in an stdio server
