"""Lesson 13: call compare_occupations over stdio.

uv run python docs/lessons/13-compare-occupations/try_tool.py
"""

import asyncio
import time

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])
# SYNTHETIC CV skill list written for this lesson.
CV = ["Python", "Django", "SQL", "PostgreSQL", "Git", "Linux", "Docker", "HTML", "CSS", "JavaScript", "Java",
      "Laravel", "unit testing", "Microsoft Office"]


async def main() -> None:
    async with Client(SERVER) as client:
        print("tools:", [t.name for t in (await client.list_tools()).tools])
        t = time.perf_counter()
        res = await client.call_tool("compare_occupations", {
            "occupations": ["web developer", "software developer", "database administrator"], "known_skills": CV})
        print(f"call took {time.perf_counter() - t:.2f}s, is_error={res.is_error}, {len(res.content[0].text)} chars")
        r = res.structured_content
        for k in r["known_skills"]:
            print(f"  {k['input']:16} -> {k['linked']['title']:36} {k['confidence']:9} twins={[x['title'] for x in k['twins']]}")
        for d in r["occupations"]:
            ess, dem = d["essential_skills"], d["in_demand_tools"]
            z = d["job_zone"]
            print(f"\n{d['input']}: ESCO '{d['esco']['title']}', O*NET '{d['onet']['title']}', "
                  f"{z['name'] if z else 'no job zone'}")
            print(f"  in-demand known {sum(x['known'] for x in dem)}/{len(dem)}: {[x['title'] for x in dem if x['known']]}")
            print(f"  essential known {sum(x['known'] for x in ess)}/{len(ess)}")
        print("\nshared in-demand:", r["shared_in_demand_tools"])
        print("note:", r["note"])
        for bad in ({"occupations": []}, {"occupations": ["a", "b", "c", "d", "e"]}):
            e = await client.call_tool("compare_occupations", bad)
            print("bad input ->", e.content[0].text.splitlines()[0][:120])


asyncio.run(main())
