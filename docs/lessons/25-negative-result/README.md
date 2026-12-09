# Lesson 25: A negative result, and measuring the model instead of the safety net (2026-12-10)

Goal: in posting answers, the model sometimes recommends practice sites from memory (W3Schools, GeeksforGeeks on
test t08). Try to make it fetch sources with get_prep_material instead. Before that, make sure the eval can see
the problem.

---

## 1. Terms

- **Safety net vs. behaviour**: Lesson 24's code fallback removes RED lines, so the *user* never sees them. But
  then `no_red` on the final answer passes every time, and the eval can't see whether the *model* behaves. A check
  must measure the thing you want to improve.
- **Negative result**: a change that was tried, measured and rejected. It is worth recording: it saves the next
  person from trying it again, and it shows the decision rule works in both directions.
- **Ceiling**: when the dev set is almost all passing, it can't show improvements any more. Add harder cases.

## 2. Eval changes (src/pathway_atlas/eval/agent.py, eval/agent_gold_dev.yaml v0.2)

- `no_red` fails when the code fallback had to remove a RED line (`red_removed`): it measures the model again.
- `tools_all` (optional): the agent must call *all* of these tools, not just one.
- New synthetic dev cases d11-d14, written before any run: d11 posting + "how should I prepare, where can I
  practise?" (needs analyze_job_requirements AND get_prep_material); d12 posting as one paragraph (no bullets,
  so the posting router does not fire); d13 and d14 practice questions.
- Test baseline recomputed from the saved runs with the stricter `no_red` (no rerun, agent unchanged): 9,9,9 -> 8,8,8
  (t08 named RED sites in all 3 runs; the fallback removed them).

## 3. The experiment

| version | dev (14 cases) runs | always fail |
|---|---|---|
| current agent | **14, 13, 14** | none (d11 flaky: tool 1x) |
| + posting note: "if they ask how to prepare, call get_prep_material for the 2-3 main missing skills, name only its resources" | 11, 11, 12 | d02, d11 |

Decision rule: the new version's best run (12) is below the old worst (13), so it is **worse**. Reverted; nothing
committed to agent.py.

## 4. What we learned

- **More instructions can make the model do less.** With the extra sentence, d11 never called get_prep_material
  (it called compare_occupations), wrote a week-by-week plan from memory and named RED sites. A longer note
  competes with the first instruction in the same note.
- **The current agent is already good on dev**: the RED-naming problem appears on test (t08) but no dev case
  triggers it, so there is nothing on dev to tune against. Tuning on t08 would turn the test set into dev data.
- Next attempt needs a dev case that reliably reproduces the problem first (a posting for a tool our map does not
  cover, like Selenium, asking "where can I learn it?").

## 5. Undo

`git revert` the commit "Eval: stricter no_red, tools_all, dev d11-d14". The agent itself was not changed.

## Check questions

1. Why did `no_red` stop measuring anything after Lesson 24, and how does `red_removed` fix that?
2. The new note made d11 worse. Give one reason why adding an instruction can reduce tool use.
3. Why not tune the prompt on t08, the case that shows the problem?
