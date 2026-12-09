# Lesson 24: When prompting stops working, move the rule into code (2026-12-10)

Goal: fix the two dev cases that failed every run in Lesson 23. d08 is a titled posting where the model picks the
wrong tool. In d02 the repair turn keeps naming a forbidden source. Judge the fix with `--repeat 3` and the
decision rule written in Lesson 23.

```bash
uv run pathway-atlas eval-agent --repeat 3 --name posting_router_dev                                   # dev
uv run pathway-atlas eval-agent --gold eval/agent_gold_test.yaml --repeat 3 --name posting_router_test  # test
```

---

## 1. Terms

- **Router**: code that decides which path a request takes. An *LLM router* lets the model decide. A *rule-based
  router* uses a fixed test (here a regex). It is cheap, predictable and easy to test, but it only sees what the
  rule looks for.
- **Guard**: a check in code on the model's output, e.g. "no RED source named" (Lesson 20).
- **Fallback**: what the code does when the model still gets it wrong after being asked to fix it.
- **Tool description**: the docstring the MCP server publishes for each tool. Every client's model reads it, so
  it guides tool choice for Claude Code and other clients too, not just our agent.

## 2. What changed (src/pathway_atlas/agent.py, mcp_server.py)

1. **Tool descriptions**: `analyze_job_requirements` now says "use it whenever the user pastes a posting, even a
   short one". `compare_occupations` says "not for a pasted job posting". They used to invite d08's mistake:
   compare_occupations said "start a gap analysis from a CV", and d08 asks "I know HTML and CSS, what do I need?"
2. **Posting router**: `looks_like_posting()` treats 2+ bullet or numbered lines as a pasted posting. When it
   matches, `system_prompt()` adds a short note: call analyze_job_requirements first, and put practice tips,
   project ideas and time estimates under an "(AI-generated)" heading. The note goes into the first system message
   because the model's chat template may not render a second system message.
3. **RED repair quotes the lines**: the repair message lists the exact lines that name a RED source and says
   "delete these lines completely, do not reword them" (before, it only gave the names).
4. **Code fallback**: if a RED name is still there after the repair turn, `strip_red_lines()` removes those lines
   and the result records them in `red_removed`. The CLI and the eval summary show the count
   ("RED lines removed N"), so it is never hidden.

## 3. Measurements (same day, same cards, qwen3.6:35b)

| step | dev runs | always fail |
|---|---|---|
| Lesson 23 baseline | 8, 8, 8 | d02 (no_red), d08 (tool) |
| + tool descriptions only | 8, 8, 8 | d02 (label), d08 (tool) |
| + router note (= committed) | **10, 10, 10** | none |

Test, measured once after committing: **8, 8, 8** (old: 6, 8, 8). Always fail: t03 (no_unknown 3x), t09 (label
3x). t08 (the test posting twin) is now always pass.

Decision rule: new worst run (dev 10, test 8) >= old best run (dev 8, test 8), so the change counts as **better**.

## 4. What we learned

- **Descriptions alone moved d02 but not d08.** With the descriptions alone, d02 started calling get_prep_material
  and no longer named W3Schools, but it then wrote practice tips with no "(AI-generated)" label. The case went from
  one failure to another. Always look at *which check* fails, not only pass/fail.
- **A narrow rule in code beat general prompt text.** SYSTEM already said "even when it starts with a job title".
  The same instruction, given only when the input really is a posting, worked every time. A specific note at the
  right moment works better than a general rule the model has to apply itself.
- **Quoting the bad lines fixed the repair.** All 3 dev repairs succeeded without the code fallback. The fallback
  stays as a safety net, because the user must never see a RED source.
- **Limits of the router**: a posting pasted as one paragraph (no bullets) won't match, and two bullet points in
  a non-posting question will. Both are possible. The 2-line threshold is a guess that fits our gold sets.
- **t03 got worse** (flaky -> always fail, no_unknown: a URL that is not in any tool result). We measured test
  once and changed nothing because of it (evaluation-protocol.md). It stays as an open item.

## 5. Undo

`git revert` the commit "Agent: posting router ...". No data, index or settings changed.

## Check questions

1. Why does the posting note go into the first system message instead of a new message after the user's?
2. d02 passed `no_red` after the description change. Why did the case still count as "always fail"?
3. Name one posting the router would miss, and one non-posting it would wrongly treat as a posting.
4. Why keep `strip_red_lines()` when the repair message alone fixed every dev run?
