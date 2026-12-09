"""Lesson 9 throwaway: start toy_server.py as a subprocess, list its tools, call one."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("toy_server.py"))])


async def main() -> None:
    async with Client(SERVER) as client:
        print("server:", client.server_info.name)
        for tool in (await client.list_tools()).tools:
            print("tool:", tool.name, "|", tool.description)
            print("input schema:", json.dumps(tool.input_schema))
        result = await client.call_tool("word_count", {"text": "learn SQL and Git for a junior developer job"})
        print("content:", [c.text for c in result.content])
        print("structured:", result.structured_content)


asyncio.run(main())
