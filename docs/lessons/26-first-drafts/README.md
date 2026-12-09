# Lesson 26: Look at the first draft, not only the final answer (2026-12-10)

Goal: reproduce "the model names RED practice sites from memory" on dev, then try a fix in code.

---

## 1. Terms

- **First draft**: the model's answer before the repair turn (Lesson 20). The eval used to see only the answer
  *after* repair, so a model that writes "LeetCode" and then removes it on request looked perfect.
- **Nudge**: a code-side check on what the model *did* (its tool calls), with one extra turn if it skipped a step.
  Unlike more prompt text, it fires only when the step was really skipped.

## 2. Changes kept

- `run()` returns `first_draft = {"unknown_urls", "red_names"}`: what triggered the repair. Saved in eval rows;
  the summary prints "first drafts naming RED N". Agent behaviour unchanged.
- Dev v0.3: d15 (Flutter/Firebase posting, "where can I learn?") and d16 (DevOps intern posting, "which sites?"),
  synthetic, written before any run.

## 3. What the first drafts showed (dev, 16 cases, 3 runs)

- RED names in first drafts: d11 (LeetCode, HackerRank) and d12 (GeeksforGeeks, W3Schools), **every run**. The
  repair turn removed them every time, so final answers were clean.
- Invented urls in first drafts: d08, d11, d15, d16 (d15 also keeps one after repair: always fails).
- Baseline runs (same agent, two sessions of 3): 15, 15, 15 and 14, 14, 15.

## 4. Tried and rejected: the practice nudge

If the question asks how to prepare / where to learn or practise (regex) and the model answers without calling
get_prep_material, send it back once (tools enabled): "call get_prep_material for the missing skills first".

| | runs | first drafts naming RED | practice cases calling get_prep_material |
|---|---|---|---|
| baseline | 15,15,15 / 14,14,15 | 6 | some |
| + nudge | 15, 13, 14 | 6 | all (d02, d11, d15, d16 now too) |

It worked for tool use: final answers named the license-checked sources (CS50x, roadmap.sh, MIT OCW). But it did
**not** change what it was for: d11's first draft still named LeetCode and HackerRank, although no tool result
contains them. Decision rule: tie (no run total better, no always-fail case fixed) -> keep the simpler agent.
Removed.

## 5. What we learned

- **The model adds famous sites from memory even when it has good sources.** Neither prompt text (Lesson 25) nor
  a nudge stopped it. The working protection is the code layer: RED guard -> repair turn -> line removal. The
  user never sees a RED name; the eval now shows how often the layer was needed.
- **An eval can hide the problem it should measure.** The repair turn made d11/d12 look perfect. Recording the
  first draft made the hidden behaviour visible without changing the agent.
- A change can improve something real (tool use) and still be a tie on the agreed checks. The rule was written
  first, so we follow it; a future check ("practice answers cite a get_prep_material source") could capture it.

## 6. Undo

`git revert` the commit "Eval: record first drafts; dev d15-d16; Lesson 26".

## Check questions

1. Why did d11 pass every run although its first draft always named LeetCode?
2. The nudge made the agent call the right tool more often. Why was it still not kept?
3. Which code layer actually keeps RED names away from users?
