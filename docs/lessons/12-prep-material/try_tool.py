"""Lesson 12: call get_prep_material over stdio. uv run python docs/lessons/12-prep-material/try_tool.py [skill] [job]"""

import asyncio
import json
import sys

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])


async def main() -> None:
    skill = sys.argv[1] if len(sys.argv) > 1 else "postgres"
    job = sys.argv[2] if len(sys.argv) > 2 else "database administrator"
    async with Client(SERVER) as client:
        print("tools:", [t.name for t in (await client.list_tools()).tools])
        res = await client.call_tool("get_prep_material", {"skill": skill, "occupation": job})
        if res.is_error:
            print("error:", res.content[0].text)
            return
        r = res.structured_content
        print(json.dumps({k: r[k] for k in ("importance", "evidence", "practice_sources", "note")}, indent=1,
                         ensure_ascii=False))
        print("skill:", r["skill"]["title"], "| twins:", [t["title"] for t in r["twins"]])
        print("alternatives:", [a["title"] for a in r["alternatives"]])
        print("occupation:", {k: v and v["title"] for k, v in r["occupation"].items()})
        print("related:", [h["title"] for h in r["related"]])
        print("chars returned:", len(res.content[0].text))
        bad = await client.call_tool("get_prep_material", {"skill": "  "})
        print("empty skill ->", bad.content[0].text)


asyncio.run(main())
