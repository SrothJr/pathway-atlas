# Evaluation protocol (dev set vs test set)

How we measure changes without fooling ourselves. Applies to every future session.

## The two gold sets

| file | role | questions | rule |
|---|---|---|---|
| `eval/gold_v0.yaml` | **dev** (tuning) | 36 (28 short + 8 long postings, 1 Bangla) | Try ideas, tune knobs, read misses. Its scores are optimistic. |
| `eval/gold_v1.yaml` | **test** (held out) | 33 (6 Bangla, 10 postings) | Only *measure*. Never change a setting *because* v1 got better. |
| `eval/gold_v2.yaml` | **test** (held out) | 10 long postings (1 Bangla) | Same rule. Used once for the Lesson 11 split-vs-whole test. |

Both are synthetic and hand-written. Right answers were judged from card titles before running any search.

## Why

Every knob tuned on a question set also learns that set's quirks (**overfitting**). Example from Lesson 8: RRF
weight 0.3 was best on v0. On v1, 0.3, 0.5 and 1.0 all tie on hit@1, and the less-tuned ones find more posting
cards. Hybrid itself generalised; the exact weight partly didn't.

## Workflow for a change (new chunking, model, prompt, tool search...)

1. Tune/compare on v0: `uv run pathway-atlas eval-retrieval ...` and `eval-answers`.
2. Pick the setting on v0 alone. Write it down (DECISIONS.md) *before* step 3. Better: pre-register the
   comparison and the decision rule before even running dev, and commit the code before the test run (Lesson 11).
3. Measure once on v1: `--gold eval/gold_v1.yaml`. Report it, even if it's worse.
4. If v1 disagrees, don't switch on v1's evidence. Note the candidate and re-check it when the dev set grows.
5. Bug fixes found by reading v1 answers (e.g. wrong answer language) are OK if no v1 score is being optimised.
   Say so in the commit/STATUS.
6. Once v1 has been used to tune anything, it becomes dev data. Then write a new held-out set (v2).

## Reading the numbers

- One question = 1/28 (0.036) on v0 and 1/33 (0.030) on v1. Treat differences of 1-2 questions as noise.
- The agent (`eval-agent`) is NOT repeatable even at temperature 0 (Lesson 21). Measured with `--repeat 3`
  (Lesson 23): test runs gave 6, 8, 8 in one session; dev gave 8, 8, 8. Always compare agent changes with
  `--repeat 3` (or more) on both sides, in the same session.
  Baseline (Lesson 26, dev v0.3 = 16 cases): dev 15,15,15 and 14,14,15 (always fail d15); test 8, 8, 8
  (always fail t03; t08 names RED sites, removed by the code fallback).
- **Model state (Lesson 28):** answers depend on the state of the loaded model, not only on code/model/version.
  Session 14: d04 failed in every run during one model load and passed in every run after a reload (same code,
  model digest, Ollama). Repeats inside one warm load are not independent. Since Lesson 28, `--repeat` unloads
  the chat model before every run (fresh load); then 5 runs were identical (dev 15x5, test 8x5). Rows and the
  header record Ollama version + model digest. **Baseline (Ollama 0.40.21, fresh loads):** dev 15 (always fail
  d15), test 8 (always fail t03 cited, t08 no_red). Results before Lesson 28 (warm loads) may mix in load noise:
  the docstring sensitivity below and the L25/L26 rejections were measured that way.
  **Baseline since end of Session 17 (0.40.21, CUDA, 970 cards / 46 hand-written edges, fresh loads, --repeat 3):**
  dev 16, test 10 (no failures). SUPERSEDED, see below.
  **Baseline since Session 19 (same setup, Ollama server restarted 2026-12-11 17:47):** dev 15 (d02), old test 9
  (t02), held-out v2 8 (v05, v07). Session 17 code + index re-run on this server also gave 15/9: a server restart
  alone can move one case. Compare agent changes within one server session, A and B back to back.
  **Baseline since Session 20 (Ollama 0.40.22, 2026-12-16, draft-triggered prep nudge):** dev 19/19 (v0.4,
  19 cases), old test 9 (t02), held-out v2 9 (v05). Not an A/B: the Ollama version changed between sessions.
  **Session 21 (same server, per-tool O*NET urls):** dev 18 (d16), old test 9 (t03), v2 9 (v05).
  **Session 22 (+146 official-doc sources, dev v0.5):** dev 18 (d02), old test 9 (t03), v2 9 (v05).
  **Session 23 (url safety net; scores cannot move by design):** dev 18 (d02, urls removed 3/3). A case run alone
  can differ from the same case inside the full set (d02 alone 3/3 pass): compare only full-set runs.
  **Session 24 (exercise nudge, dev v0.6 = 22 cases):** dev 21 (d02), old test 9 (t03), v2 10.
  **Held-out v3** (written Session 24, before any run; replaces saturated v2): baseline 8 (w03 no citation, w09
  step limit). Next fix rounds are measured on v3 + old test.
  **Session 25 (citation ids, reverted):** dev 19 -> 20 -> 19 over three variants, against 21 baseline. Hiding
  urls stops pattern-building (d02) but hides what a source is, so "which site" answers fill in urls from memory.
  **Session 26 (dev v0.7 = 28 cases; MAX_STEPS 12):** baseline dev 25 (d02, d24, d26); after: dev 26 (d02, d26),
  v3 9 (w03), old test 9 (t03). The merged tracing code (off) reproduced dev 25 exactly before the change.
  "naming unsourced sites" (Lesson 32): with the repair turn dev 3/48 (all d15 "tools do not cover ... YouTube",
  a false alarm), test 0. Read `first_draft.unsourced_names` for what the model wrote before repair.
- **GPU backend (Lesson 30):** baselines are on CUDA. After a crash Ollama silently fell back to Vulkan (dev 11-12,
  test 10, slower). Before an eval, check server.log shows `loaded CUDA backend` (command in Lesson 30).
- Read `first_draft` in the jsonl too: the repair turn can hide RED names and invented urls (Lesson 26).
- `no_red` measures the model: a line the code fallback removed counts as a failure (Lesson 25).
- Tool descriptions are part of the prompt: the agent sends every tool's docstring with every question. Changing one
  word in get_prep_material's docstring moved d04/d07, which never call that tool (10,10,10 -> 10,8,8). Treat a
  docstring edit as an agent change: measure it with --repeat 3. (Measured on warm loads; may be partly load
  noise, see Lesson 28.)
- Decision rule for agent changes (written before use): a change is **better** only if (a) its worst run is at
  least as good as the old best run, or (b) at least one case moves from "always fail" to "always pass" and no
  case moves the other way. Anything else is a **tie**: keep the simpler version.
- hit@1 / MRR = is the best card first. recall@10 = are *all* right cards near the top (matters for postings).
- Answer checks (`eval-answers`) are mechanical: valid citations, uncited sentences, cites a gold card. They don't
  check faithfulness (does the source really say it); that's the LLM-judge work in Phase 6.

## Ideas for v2 (when needed)

More dev questions so knobs can be re-checked: postings with tools not in the corpus (like Flutter), more
Bangla, mixed Bangla-English postings, CV-style "I know X, Y" questions, BD-specific facts that should
get "not covered by the sources".
- (Done in Lesson 11: long postings, dev 8 + test v2 10.) Next: more Bangla/mixed long postings (the one Bangla
  v2 posting lost with splitting), postings written by someone other than the splitter's author.
