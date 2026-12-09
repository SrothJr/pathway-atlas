# Lesson 20: Evaluating the agent (gold set + mechanical scorer) (2026-12-10)

Goal (Phase 5, step 2): stop judging the agent by reading 5 answers. Write down what a good answer must do,
check it in code on a dev set, improve on dev only, measure once on a held-out test set.

Run from the repo root. Needs Qdrant, Ollama (`bge-m3`, `qwen3.6:35b`) and `uv run pathway-atlas build-graph`.

```bash
uv run pathway-atlas eval-agent                                   # dev split (tune here)
uv run pathway-atlas eval-agent --gold eval/agent_gold_test.yaml  # test split (measure only)
```
About 45 s per split. Full answers go to `data/cache/agent_eval/<name>.jsonl` (gitignored).

---

## 1. Terms

- **Gold set**: questions written by hand together with what a good answer must do (Lesson 3, now for an agent).
- **Dev / test split**: tune on dev, measure on test once (docs/knowledge/evaluation-protocol.md). Each split has
  10 synthetic cases: 2 learning-order, 2 pasted postings, 1 prerequisite check, 1 job comparison, 1 practice
  material, 1 "where to practise", 2 that the tools cannot answer (salary/hiring, BD exam facts).
- **Mechanical check**: a rule code can test without another LLM: was a tool called, are the urls real, is a
  word present. Cheap, repeatable, but blind to meaning. (An **LLM judge**, which reads for meaning, is Phase 6.)
- **Guard** (or **output check**): a mechanical check that runs *inside* the agent and triggers a repair turn,
  rather than only being measured afterwards. Lesson 19 had one for urls; this lesson adds one for RED sources.

## 2. The checks (`src/pathway_atlas/eval/agent.py`)

| check | passes when | applies to |
|---|---|---|
| tool | at least one expected tool was called | cases that need a tool |
| cited | at least one url cited | `cite: true` |
| no_unknown | every url appears in some tool result | all |
| label | "AI-generated" appears | `advice: true` |
| no_red | no RED source from the license survey is named | all |
| mention | expected words appear (on-topic check) | `mention: [...]` |
| decline | the answer says the data doesn't cover it (regex) | `decline: true` |
| finished | answered before the step limit | all |

A case passes when every applicable check passes.

## 3. What happened

| run | dev | test |
|---|---|---|
| baseline prompt (Lesson 19) | 6/10 | 7/10 |
| prompt v1 (posting rule, practice rule, decline rule, label heading) | 8/10 | - |
| prompt v2 (+ "try the tool first", titled postings, general skill) | 7/10 | - |
| prompt v2 + RED-source repair guard (frozen, commit 4c9fa11) | 9/10 | **8/10** |

Per check on test, before -> after: tool 6/8 -> 8/8, label 1/3 -> 3/3, no_red 9/10 -> 9/10, cited 7/7 -> 6/7.

Lessons:
- **The baseline failures were the same on dev and test**: pasted postings sent to compare_occupations, RED sites
  (LeetCode, HackerRank, GeeksforGeeks) named from memory, advice without labels. So the dev set was representative.
- **Fixing one rule can break another.** "Say the tools do not cover this" made d09 decline without even trying
  the tool. Prompt rules interact, which is why every change is re-run on the whole set.
- **v1 -> v2 went 8 -> 7, but the failures moved** (d02 now named W3Schools, d09 got fixed). On 10 cases, 1 case
  is noise. Prompt-only fixes for "never name X" are unreliable; a **guard in code** (like the url check) is
  reliable *for the check*, so v3 added one.
- **The scorer and the gold set had bugs too.** The decline regex missed "not directly available" (fixed before
  any test run). d09 required an "AI-generated" label although a perfect answer gives no advice (dev case fixed,
  logged in the file's changelog; the test twin t09 is left as written).
- **Test failures, read but not tuned on:** t09: the repair turn removed the RED recommendation but wrote "LeetCode
  or GeeksforGeeks are excluded", still naming them (candidate: repair text "do not mention them at all"). t03: the
  graph has no machine-learning edges; the agent said so and gave labeled advice (a data gap, not a prompt bug).
- d08 (titled frontend posting -> compare_occupations) still fails on dev; its test twin t08 now passes.

## 4. Limits

10 + 10 cases, temperature 0, one model. A mechanical pass does not mean a good answer: the checks cannot see a
wrong learning order, a misread posting or a contradiction. Before trusting a score, read a few answers in
`data/cache/agent_eval/`.

## 5. Check questions

1. Why is the test baseline measured *before* the prompt change, and only once after?
2. v1 scored 8/10 and v2 7/10 on dev. Was v2 worse? What would you need to know?
3. Why put the RED-source check in the agent code instead of only adding a sentence to the prompt?
4. The scorer's decline regex was wrong. Why was it OK to fix it, but not OK to edit t09 after seeing its result?
5. Name one bad answer that would still pass every check.

## 6. Undo

`git revert` the lesson commits. No new dependencies. Delete `data/cache/agent_eval/` to drop saved answers.
