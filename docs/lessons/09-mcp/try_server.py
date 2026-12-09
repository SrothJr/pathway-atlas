"""Lesson 9: talk to the real Pathway Atlas MCP server over stdio, like Claude Desktop or an agent would.

Run from the repo root: uv run python docs/lessons/09-mcp/try_server.py ["your query"]
"""

import asyncio
import json
import sys
import time

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])


def show(label: str, result) -> None:
    print(f"\n== {label}  (is_error={result.is_error})")
    if result.is_error:
        print("  ", result.content[0].text[:300])
        return
    for c in result.structured_content["results"]:
        print(f"  {c['score']:.3f}  {c['kind']:10} {c['title']}  [{c['source_id']}]")


async def main() -> None:
    async with Client(SERVER) as client:
        print("server:", client.server_info.name, "| instructions:", client.instructions)
        tool = (await client.list_tools()).tools[0]
        print("tool:", tool.name, "| annotations:", tool.annotations)
        print("input schema:", json.dumps(tool.input_schema)[:400], "...")

        calls = [
            ("posting line", {"query": "Experience with Git and Linux command line", "limit": 5}),
            ("jobs only", {"query": "build REST APIs with Python", "kinds": ["occupation"], "limit": 3}),
            ("Bangla", {"query": "ডেটাবেস পরিচালনা", "limit": 3}),
            ("new query", {"query": sys.argv[1] if len(sys.argv) > 1 else f"test query {time.time()}",
                           "limit": 2}),
            ("limit too big", {"query": "SQL", "limit": 500}),
            ("empty query", {"query": "   "}),
        ]
        for label, args in calls:
            t = time.perf_counter()
            res = await client.call_tool("search_resources", args)
            show(f"{label} {args} {time.perf_counter() - t:.2f}s", res)


asyncio.run(main())
