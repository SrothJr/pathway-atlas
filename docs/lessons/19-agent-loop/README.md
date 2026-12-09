# Lesson 19: A raw agent loop (ReAct) over our MCP tools (2026-12-10)

Goal (Phase 5, step 1): a local model that decides which of our 6 MCP tools to call, reads the results, and
answers with citations. Written by hand, no framework, so every moving part is visible. LangGraph comes later.

Run from the repo root. Needs Qdrant, Ollama (`bge-m3`, `qwen3.6:35b`) and `uv run pathway-atlas build-graph`.

```bash
uv run pathway-atlas agent "I know Python and HTML. I want to become a Django developer. What should I learn?"
```

---

## 1. Terms

- **Agent**: an LLM in a loop that can take actions (call tools), see the results, and decide what to do next.
- **ReAct** ("reason + act"): the loop pattern. Think -> act (tool call) -> observe (tool result) -> repeat ->
  answer. Here the "thinking" is implicit in which tool the model picks.
- **Tool calling**: we send the model a list of tools (name, description, JSON Schema of the arguments). The
  model can reply with `tool_calls` instead of text. **The model never runs anything**: our code runs the tool and
  sends the result back as a `tool` message.
- **Turn**: one model call. A run is usually 2-3 turns: tools, maybe more tools, then the answer.
- **Step limit**: max turns (8), so a confused model can't loop forever. At the limit it must answer from what it
  has.
- **Where the LLM lives**: in the *client* (this agent). The MCP tools stay LLM-free (DECISIONS). The same tools
  work with any MCP client (Claude Desktop, an IDE) that brings its own model.
- **Citation check**: code (not the model) checks that every url in the answer appears in some tool result.
- **Repair turn**: if the check fails, the model gets ONE extra turn, told exactly which urls are unknown.

## 2. Toy (`toy_tool_call.py`)

One toy tool (course prices, toy data). The model asked for two calls in ONE turn (parallel tool calls), our code
ran them, and the second turn answered "$300 more". First call 19 s (model loading into GPU), then 0.3 s.

## 3. The project loop (`src/pathway_atlas/agent.py`)

1. Start our MCP server as a subprocess and connect a real MCP client (stdio), like Lessons 9-18's try scripts.
2. MCP tool list -> Ollama tool list. Both use JSON Schema, so it is only a rename (`input_schema` ->
   `parameters`).
3. Loop: model turn -> run each requested tool via MCP -> append results (cut at 12,000 characters, and the model
   is told) -> repeat. Tool errors are passed back as text, so the model can retry with better arguments.
4. Final answer -> citation check -> at most one repair turn -> report what is still unknown (never hidden).
5. Trace (tool, arguments, size, time) goes to stderr. Nothing is saved; the question goes only to local Ollama.

## 4. Results (`try_agent.py`, 5 synthetic questions, temperature 0)

| question | tools the model chose | time | citation check |
|---|---|---|---|
| Know Python + HTML, want Django | plan_learning_path | 3.2 s | 3 urls, all from tools |
| Pasted Java backend posting + my skills | compare_occupations, plan_learning_path | 5.6 s | **0 urls cited** |
| Ready for Kubernetes? (Linux, Python) | check_prerequisites | 3.9 s | 2 invented ESCO urls (one with a typo) -> fixed by repair |
| Data analyst vs DBA (Excel, SQL) | compare_occupations | 8.8 s | `/esco/skill/<occupation id>` invented -> fixed by repair |
| Average salary in Dhaka | none | 2.0 s | declined: not in the tools |

Lessons from the run:
- **Mechanical checks catch what reading misses.** 2 of 5 answers had invented urls that looked right.
- **The check itself needed a fix**: ESCO ids are `http://`, the model writes `https://`. Same resource, so the
  check ignores the scheme and a trailing slash. A wrong path (`/skill/` for an occupation) still fails.
- **What the check can't see**: a missing citation (Q2 cited nothing), advice not labeled AI-generated, sources
  named from memory (Q2 suggested LeetCode/HackerRank, which our license survey rates RED for content), and
  small contradictions (its table said "Priority 1: Spring Boot", its plan put SQL first).
- **Tool choice**: for a pasted posting the model used compare_occupations instead of analyze_job_requirements.

These are prompt and evaluation problems. Five questions are too few to tune on (Lesson 8: tuning on the test set
overfits). Next: a small agent gold set with checks for citation rate, AI-generated labels, tool choice.

## 5. Check questions

1. Who runs the tool: the model or our code? Why does that matter for safety?
2. Why is the LLM allowed here but not inside the MCP tools?
3. What does the step limit protect against, and what happens when it is hit?
4. The citation check found 0 problems in Q2, but Q2 is still a bad answer for citations. Why?
5. Why not keep tweaking the system prompt until all 5 questions look perfect?

## 6. Undo

`git revert` the commit. No new dependencies (httpx and mcp were already installed).
