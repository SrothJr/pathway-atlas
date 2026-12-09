"""Lesson 10: call analyze_job_requirements on the MCP server over stdio with a longer synthetic posting.

uv run python docs/lessons/10-job-requirements/try_tool.py [posting.txt]
"""

import asyncio
import sys
import time
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])

# SYNTHETIC posting written for this lesson (not copied from any real ad).
POSTING = """Junior Backend Developer (Python)
We are hiring for our Dhaka office.

Requirements:
- BSc in CSE or related field
- 1-2 years of experience (freshers with strong projects may apply)
- Must know Python and Django REST framework
- Experience with PostgreSQL and writing SQL queries
- Familiarity with Git, Docker and Linux command line
- Knowledge of unit testing is a plus
- Good communication skills in English
Salary: negotiable
"""


def titles(cards: list[dict]) -> str:
    return ", ".join(f"{c['title']} ({c['kind']})" for c in cards)


async def main() -> None:
    text = Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else POSTING
    async with Client(SERVER) as client:
        names = [t.name for t in (await client.list_tools()).tools]
        print("tools:", names)
        t = time.perf_counter()
        res = await client.call_tool("analyze_job_requirements", {"posting": text})
        print(f"call took {time.perf_counter() - t:.2f}s, is_error={res.is_error}")
        if res.is_error:
            print(res.content[0].text)
            return
        r = res.structured_content
        print("title:", r["title"])
        print("occupations:", titles(r["occupations"]))
        print("matches:", titles(r["matches"]))
        for q in r["requirements"]:
            print(f"  - {q['requirement']}: {titles(q['matches'])}")
        print("set_aside:", r["set_aside"], "| skipped:", r["skipped"])
        bad = await client.call_tool("analyze_job_requirements", {"posting": "x" * 20_001})
        print("too long ->", bad.content[0].text)


asyncio.run(main())
