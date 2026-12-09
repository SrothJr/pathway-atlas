"""Lesson 19 toy: one tool call round trip with Ollama (no MCP yet). Toy tool, toy data.

Run: uv run python docs/lessons/19-agent-loop/toy_tool_call.py
"""

import json
import time

import httpx

URL, MODEL = "http://localhost:11434/api/chat", "qwen3.6:35b"
PRICES = {"python course": 0, "aws certification": 300}  # TOY data


def course_price(name: str) -> dict:
    return {"name": name, "usd": PRICES.get(name.lower())}


TOOLS = [{"type": "function", "function": {
    "name": "course_price", "description": "Price in USD of a course by name (null if unknown).",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}}]


def chat(messages):
    t = time.perf_counter()
    r = httpx.post(URL, timeout=600, json={"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False,
                                           "think": False, "options": {"temperature": 0}})
    r.raise_for_status()
    msg = r.json()["message"]
    print(f"  [model answered in {time.perf_counter() - t:.1f}s]")
    return msg


messages = [{"role": "user", "content": "How much more does the AWS certification cost than the Python course?"}]
step = 0
while True:
    step += 1
    msg = chat(messages)
    messages.append(msg)  # the model's turn goes into the history, tool calls included
    if not msg.get("tool_calls"):
        print(f"step {step}: FINAL ANSWER -> {msg['content']}")
        break
    for call in msg["tool_calls"]:
        fn = call["function"]
        result = course_price(**fn["arguments"])  # WE run the tool; the model only asked for it
        print(f"step {step}: model asked {fn['name']}({fn['arguments']}) -> {result}")
        messages.append({"role": "tool", "tool_name": fn["name"], "content": json.dumps(result)})
