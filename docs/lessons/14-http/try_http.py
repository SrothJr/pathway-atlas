"""Lesson 14: test the MCP server over Streamable HTTP (start it first: uv run pathway-atlas mcp --http).

uv run python docs/lessons/14-http/try_http.py [http://127.0.0.1:8000/mcp]
"""

import asyncio
import sys
import time

import httpx
from mcp import Client

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/mcp"


async def main() -> None:
    async with Client(URL) as client:
        print("server:", client.server_info.name, "| tools:", [t.name for t in (await client.list_tools()).tools])
        calls = [
            ("search_resources", {"query": "Linux command line", "kinds": ["tool"], "limit": 3}),
            ("analyze_job_requirements", {"posting": "Junior PHP developer: PHP, MySQL, Git. BSc in CSE."}),
            ("get_prep_material", {"skill": "SQL", "occupation": "data analyst"}),
            ("compare_occupations", {"occupations": ["web developer", "database administrator"],
                                     "known_skills": ["Python", "SQL", "Git"]}),
        ]
        for name, args in calls:
            t = time.perf_counter()
            r = await client.call_tool(name, args)
            print(f"  {name:26} is_error={r.is_error}  {time.perf_counter() - t:.2f}s  {len(r.content[0].text)} chars")

        # 20 calls at once, each with a new query (forces new embeddings + cache writes in parallel threads)
        stamp = time.time()
        t = time.perf_counter()
        rs = await asyncio.gather(*[client.call_tool("search_resources", {"query": f"skill test {stamp} {i}",
                                                                          "limit": 2}) for i in range(20)])
        print(f"  20 parallel new queries: errors={sum(r.is_error for r in rs)}  {time.perf_counter() - t:.2f}s")

    # Raw HTTP: DNS-rebinding protection must refuse foreign Host / Origin headers
    hdr = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "MCP-Protocol-Version": "2025-06-18"}
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    async with httpx.AsyncClient(timeout=10) as http:
        for label, extra in [("normal", {}), ("forged Host", {"Host": "evil.example"}),
                             ("foreign Origin", {"Origin": "https://evil.example"})]:
            r = await http.post(URL, json=body, headers={**hdr, **extra})
            print(f"  raw {label:15} -> HTTP {r.status_code}")


asyncio.run(main())
