"""Lesson 19: run the agent on a few SYNTHETIC questions and print a compact trace.

uv run python docs/lessons/19-agent-loop/try_agent.py
Needs Qdrant, Ollama (bge-m3 + qwen3.6:35b) and `uv run pathway-atlas build-graph`.
"""

import asyncio
import time

from pathway_atlas.agent import run

QUESTIONS = [  # SYNTHETIC, written for this lesson
    "I know Python and HTML. I want to become a Django web developer. What should I learn, in what order?",
    ("Junior Backend Developer (Java)\nRequirements:\n- Java, Spring Boot\n- SQL, PostgreSQL\n- Git\n- Docker is a "
     "plus\nMy skills: Java, Git, HTML. What am I missing and how should I prepare?"),
    "Am I ready to learn Kubernetes? I know Linux and Python.",
    "Compare data analyst and database administrator for someone who knows Excel and SQL.",
    "What is the average salary of a software engineer in Dhaka?",
]


async def main() -> None:
    for q in QUESTIONS:
        t = time.perf_counter()
        r = await run(q, verbose=False)
        c = r["citations"]
        print(f"\nQ: {q.splitlines()[0][:90]}")
        print(f"   {time.perf_counter() - t:.1f}s, turns {r['turns']}, stopped {r['stopped']}, "
              f"repaired {r['repaired']}, urls cited {c['cited']}, not from tools {c['unknown_urls']}")
        for s in r["steps"]:
            print(f"   - {s['tool']}({str(s['arguments'])[:110]}){' ERROR' if s['is_error'] else ''} {s['chars']} chars")
        print("   A:", r["answer"].replace("\n", " ")[:400])


asyncio.run(main())
