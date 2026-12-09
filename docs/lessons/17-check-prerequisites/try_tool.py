"""Lesson 17: call check_prerequisites over stdio, as a real MCP client would.

uv run python docs/lessons/17-check-prerequisites/try_tool.py
Needs Qdrant (index built), Ollama with bge-m3, and `uv run pathway-atlas build-graph`.
"""

import asyncio
import time

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])
# SYNTHETIC cases written for this lesson.
CASES = [
    ("Django", []),
    ("Django", ["Python"]),
    ("Django", ["Python", "HTML", "SQL"]),
    ("React", ["JavaScript"]),
    ("Kubernetes", []),
    ("Spring Boot", ["Java"]),
    ("Python", []),            # target given in its ESCO form: twins must find the O*NET node
    ("Git", []),               # no edges into Git: no_graph_data, NOT "no prerequisites"
    ("Laravel", ["PHP"]),      # not in our map: must not invent a path
    ("design computer network", []),  # ESCO-reviewed edges
]


async def main() -> None:
    async with Client(SERVER) as client:
        print("tools:", [t.name for t in (await client.list_tools()).tools])
        for target, known in CASES:
            t = time.perf_counter()
            res = await client.call_tool("check_prerequisites", {"target": target, "known_skills": known})
            r = res.structured_content
            took = time.perf_counter() - t
            tgt = r["target"]["title"] if r["target"] else None
            print(f"\n{target!r} knowing {known} -> {tgt!r} ({r['target_link_confidence']}), status={r['status']}, "
                  f"{took:.2f}s, {len(res.content[0].text)} chars")
            for s in r["missing"]:
                w = s["why"][0]
                print(f"   learn {s['skill']['title']:32} before {w['needed_for']['title']:28} "
                      f"[{w['source']}/{w['confidence']}]")
            for s in r["covered"]:
                print(f"   covered: {s['skill']['title']}")
            if r["status"] == "target_uncertain":
                print("   alternatives:", [a["title"] for a in r["alternatives"]][:4])
        for bad in ({"target": "  "}, {"target": "Django", "known_skills": ["x"] * 51}):
            e = await client.call_tool("check_prerequisites", bad)
            print("bad input ->", e.content[0].text.splitlines()[0][:110])


asyncio.run(main())
