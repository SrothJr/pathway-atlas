"""Lesson 18: call plan_learning_path over stdio, as a real MCP client would.

uv run python docs/lessons/18-learning-path/try_tool.py
Needs Qdrant (index built), Ollama with bge-m3, and `uv run pathway-atlas build-graph`.
"""

import asyncio
import time

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])
# SYNTHETIC cases written for this lesson (gaps as a client model would pass them).
CASES = [
    {"target_skills": ["Django", "React", "Python", "Git", "Kubernetes"], "known_skills": ["JavaScript"],
     "occupation": "web developer"},
    {"target_skills": ["PostgreSQL", "MySQL", "Docker", "Laravel", "Python", "python"],
     "known_skills": ["Python", "Linux"], "occupation": "database administrator"},
    {"target_skills": ["Spring Boot", "JUnit", "Kubernetes", "TypeScript"], "known_skills": []},
]


async def main() -> None:
    async with Client(SERVER) as client:
        print("tools:", [t.name for t in (await client.list_tools()).tools])
        for case in CASES:
            t = time.perf_counter()
            res = await client.call_tool("plan_learning_path", case)
            took, r = time.perf_counter() - t, res.structured_content
            print(f"\n{case}\n  is_error={res.is_error}, {took:.2f}s, {len(res.content[0].text)} chars")
            for i, s in enumerate(r["steps"], 1):
                nf = ", ".join(w["needed_for"]["title"] for w in s["needed_for"])
                tag = "TARGET" if s["requested"] else "prereq"
                print(f"  {i:2}. {s['skill']['title']:32} {tag}{'' if s['has_graph_data'] else ' (no data)':10}"
                      f" -> {nf}")
            print("  covered:", [(c["skill"]["title"], c["needed_for"]) for c in r["covered"]])
            print("  skipped:", [(s["input"], s["reason"]) for s in r["skipped"]])
            if r["occupation"]:
                print(f"  job: {r['occupation']['title']}, {r['job_zone']['name']}; stepping stones:",
                      [s["job"]["title"] for s in r["stepping_stones"]])
        for bad in ({"target_skills": []}, {"target_skills": ["  "]}, {"target_skills": ["x"] * 31}):
            e = await client.call_tool("plan_learning_path", bad)
            print("bad input ->", e.content[0].text.splitlines()[0][:100])


asyncio.run(main())
