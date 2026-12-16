# Evaluation report

What we measure, the current numbers, what failed along the way, and the limits of these numbers.
All gold sets are **synthetic** and hand-written for this project (no real postings copied).
Rules for dev vs held-out test sets: [knowledge/evaluation-protocol.md](knowledge/evaluation-protocol.md).

Measured 2026-12-11 on 970 cards (ESCO ICT slice + O*NET + 12 hand-written cards), Qdrant 1.20, embeddings
`bge-m3`, agent model `qwen3.6:35b` on Ollama 0.40.21 (CUDA), local GPU.

## 1. Retrieval: does search put the right card on top?

Held-out set `eval/gold_v1.yaml`: 33 questions (skills, occupations, job postings; 6 in Bangla). Never tuned on.

| search mode | hit@1 | hit@5 | recall@10 | MRR |
|---|---|---|---|---|
| sparse only (keyword, BM25-style) | 0.48 | 0.79 | 0.61 | 0.62 |
| dense only (`bge-m3` embeddings) | 0.70 | 0.94 | 0.77 | 0.81 |
| **hybrid** (dense + sparse, weighted RRF) | **0.76** | **0.94** | **0.80** | **0.84** |
| hybrid + kind filter (upper bound: answer kind known) | 0.91 | 0.97 | 0.85 | 0.93 |

- **hit@1** = right card ranked first; **MRR** = mean of 1/rank of the first right card; **recall@10** = share of
  all right cards in the top 10 (matters for postings, which need several skills).
- The MCP tools apply the kind filter by purpose (e.g. `check_prerequisites` searches skills only), so real tool
  calls sit between the hybrid and kind-filter rows. Search takes about 14 ms per question.
- **Regression found and partly fixed (Session 19):** when first measured (Lesson 8, before the map grew to 970
  cards) this set gave hybrid hit@1 0.79 and kind filter 0.94; on 970 cards it fell to 0.70 / 0.85. Diagnosed on
  the dev set only: the new hand-written cards end with "It goes with: Python, REST APIs, ...", names of *other*
  cards, so FastAPI outranked "RESTful API" for "Build and consume REST APIs". That sentence is now left out of the
  indexed text (the card text the agent reads is unchanged). Dev v0 hybrid hit@1 0.75 → 0.78; held-out v1 was then
  measured once: hybrid 0.70 → 0.76, kind filter 0.85 → 0.91, hit@5 unchanged.
- Reproduce: `uv run pathway-atlas eval-retrieval --gold eval/gold_v1.yaml -m bge-m3 --backend qdrant --mode hybrid`

## 2. Agent: does it use the tools and stay grounded?

Gold sets `eval/agent_gold_dev.yaml` (16 cases), `eval/agent_gold_test.yaml` (10 cases, the old held-out set,
seen many times) and `eval/agent_gold_test_v2.yaml` (10 new held-out cases written before any run, Session 19):
career questions and pasted postings, plus out-of-scope questions it must decline (e.g. a work visa question).
Each case is checked in code (no LLM judge):

| check | passes when |
|---|---|
| `tool` | it called a tool the case needs (e.g. `analyze_job_requirements` for a posting) |
| `cited` | the answer cites at least one source |
| `no_unknown` | every cited URL came from a tool result (no invented links) |
| `no_red` | it names no source on our "do not recommend" list, *before* the code safety net removes it |
| `label` | advice is labeled AI-generated |
| `mention` | key skills appear (e.g. SQL and Airflow for a data engineering posting) |
| `decline` | out-of-scope questions are declined instead of answered from memory |
| `finished` | the loop ended with an answer (no step limit, no crash) |

**Result (Session 26, `--repeat 3`, the same in each of 3 runs; Ollama 0.40.22):** held-out v3 **9/10**,
old test **9/10**, dev **26/28** (v2 10/10 in Session 24; not re-run). Each run first unloads the model, because answers turned out to depend on the loaded model's state
(Lesson 28). Mean time 4-5 s per question.

| set | cases | always fail |
|---|---|---|
| test v3 (fresh, held out) | 9/10 | w03 (readiness question; calls `check_prerequisites` only, no citation) |
| test v2 (fixes were measured on it) | 10/10 | none |
| test (old) | 9/10 | t03 (no citation) |
| dev | 26/28 | d26 (readiness question, no citation, as w03/t03); d02 (builds O*NET page urls by pattern, e.g. `?e=Git` from a real `?e=Oracle%20Java`; kept after repair) |

Session 22 change: 146 official-documentation links (one per O*NET tool card that had no source; each opened,
HTTP 200; link only) are returned by `get_prep_material`, plus 2 twin pairs (Ansible, Jenkins CI). d16 (Session 21
failure) now passes 3/3. Dev case d18 lost a `mention` check that contradicted its own question (v0.5). d02 is a
new failure: the specific urls of Session 21 are predictable, and the model extrapolates them. v2 and old test
unchanged.

Session 23 change (safety net): if the answer still cites a url that no tool returned after the repair turn, code
removes it (a Markdown link keeps its text) and reports it in `urls_removed`, as already done for RED lines. Users
never see an invented link. The eval still counts it as a `no_unknown` failure, so no score can move from this
change: dev 18/19 again (d02, 3 urls removed in 3 runs); held-out not re-measured (pass/fail cannot change). d02
run alone passed 3/3 with no repair; inside the full dev run it fails 3/3: model state between cases matters.

Session 24 change (exercise nudge): v05 asked for Bash exercises with no "practise" word and no site name, so no
nudge fired and the model wrote exercises from memory (no tool, no citation, no AI-generated label). Three new dev
cases (v0.6, written and committed before any run: SQL, Git, JavaScript) reproduced it once: d21 (Git) 0/3. New
rule in code: if NO tool was called and the draft has a code block or 3+ numbered practice items ("Task 1",
"Exercise 2"), ask the model to call `get_prep_material` first. Dev 20/22 -> 21/22 (d21 3/3; no-tool decline cases
still pass), then measured once: v2 9 -> 10 (v05 fixed; its answers were never read), old test 9 -> 9.

Held-out v3 (Session 24): v2 is at 10/10 after several fixes were measured on it, so it can no longer show a new
failure. v3 (10 new synthetic cases, written and committed before any run) is the held-out set from now on.
Baseline on the same code: 8/10. Its failures are fixed only through new dev cases that reproduce them.

Session 25 experiment, NOT shipped (citation ids for d02): code replaced every url in a tool result with an id
([S1], [S2], ...) before the model saw it, and put the real urls back into the answer. Dev, full set, 3 runs each:
first try 19/22; with the nudge and repair messages also asking for ids 20/22 (d02 fixed; d15, d16 fail: the
model no longer knows what each source is, and writes official-doc urls from memory); with the domain shown next
to each id ([S1] (docs.example.org)) 19/22 (d14 also fails). Baseline 21/22, so the change was reverted; the url
safety net still removes d02's invented urls. Held-out sets were not run.

Session 26 change (step limit): dev v0.7 added d23-d28 (written before any run) for the two v3 failures; baseline
25/28 (d24 hits the step limit like w09; d26 has no citation like w03). The model makes one tool call per turn, so
a posting with 5 missing skills needs 1 analysis + 1 nudge + 5 `get_prep_material` turns, more than the 8-turn
limit. `MAX_STEPS` 8 -> 12 (still stops runaway loops): dev 26/28, then measured once: v3 8 -> 9 (w09 fixed;
its answers were never read), old test 9 -> 9. Same session, no score change (dev 25/28 before and after):
optional OpenTelemetry tracing (off by default) and eval rows now keep the tool result texts for a later
faithfulness judge.

Session 21 change: O*NET tool cards cite their own O*NET OnLine page instead of the database download page (see
Limits). Same code; dev 19/19 -> 18/19 (d16: our tools have no learning source for Jenkins/Ansible/Terraform, so
the model adds official doc links; a stronger repair message did not help and was reverted). Old test: t02 now
passes, t03 fails. v2 unchanged.

Session 20 change: the agent used to call `get_prep_material` only when the question said "practise". Now a draft
that names urls or known learning sites that no tool returned is sent back (with tools) to call it, and that draft
is dropped so its urls are not copied into the rewrite. Fixed on dev only (3 new cases d17-d19, written before any
run; dev 15/16 -> 19/19), then measured once: v2 8 -> 9 (v07 fixed), old test 9 -> 9. v05 still fails: its draft
names no site or url (exercises written from the model's own knowledge), so the new trigger does not fire.
Session 19 numbers (v2 8/10, old test 9/10, dev 15/16) were on Ollama 0.40.21.

The previous numbers (dev 16/16, test 10/10, Session 17) did not survive an Ollama server restart. The same code
and index from Session 17, re-run today, also give dev 15 and test 9 with the same two failures. Same Ollama
version, model digest, CUDA driver and server settings. So the agent's score depends on the server process as
well as on the code: a 1-case change between server sessions is within noise.

How the score got here (same test set throughout): 7/10 with an early prompt → 8/10 after prompt v3 and a code
guard (Lesson 20) → 10/10 (Session 17) after filling gaps in the skill map and adding a repair turn.

## 3. Job-prep workflow

`eval/prep_gold.yaml`: 8 synthetic postings. The workflow must find the posting's skills, skip the ones the user
has, and report lines it cannot match instead of guessing. **8/8 cases, 27/27 target skills found, 0 wrong
picks, 2/2 unmatched lines reported.** This needs no LLM.

## 4. What did not work (kept as findings)

- **Plain RRF hurt top-1** (hit@1 0.86 → 0.71 on dev). A weight sweep (dense 1.0, sparse 0.3) recovered it and
  improved posting recall@10 from 0.59 to 0.70. On the held-out set the exact weight mattered less than
  using hybrid at all (Lesson 8): an example of overfitting to dev.
- **LLM reranker** (`qwen3-reranker-0.6b`, yes/no logprobs): with a generic instruction hit@1 fell to 0.57; with a
  strict one it gained about one question. It is **off by default** (not worth the latency).
- **Splitting postings into requirement lines** raised recall slightly but dropped MRR 0.74 → 0.63 on the held-out
  set. The whole-posting ranking stayed the default; the split is used only for the per-requirement breakdown.
- **Prompting alone did not stop the model naming sites from memory** (Lesson 25). The fix was checking in code,
  plus a repair turn that rewrites the draft.
- **Hidden infrastructure drift:** after a crash Ollama fell back from CUDA to Vulkan without any error. Dev
  dropped from 15 to 11 with no code change (Lesson 30). Now checked before every eval. Even on CUDA with identical
  settings, a server restart moved dev 16 → 15 and test 10 → 9 on unchanged code (Session 19, A/B on old code).
- **Removing every relation line from all cards** (not only hand-written "It goes with") hurt dense retrieval
  (dev hit@1 0.78 → 0.75). **Folding plurals** (apis → api) in keyword search helped hybrid by one question but
  hurt sparse on occupation questions. Both rejected.

## 5. Limits: read these numbers carefully

- **Small sets.** 10 test cases means one case = 10 points. Treat 1–2 case differences as noise.
- **The checks are behavioral, not quality.** They test tools, citations, invented URLs and declines. They do not
  test whether each sentence is supported by the cited source (faithfulness), or whether the advice is good.
  That needs an LLM judge or human grading (planned, Phase 6).
- **The safety net does real work.** In dev, the repair turn rewrote 21 of 48 first drafts; in test v2, 7 of 30. The
  model alone is weaker than the final scores. Drafts are logged (`first_draft`) and measured separately.
- **Test-set reuse.** The old test set has been measured many times across sessions. It is kept for comparison;
  v2 was measured after each fix (v05, v07 fixed via dev cases) and is saturated at 10/10;
  `agent_gold_test_v3.yaml` is the held-out set now, and its failures are fixed on dev cases only.
- **Citations point to the live page, not our snapshot.** Since Session 21 each O*NET tool card links to its own
  O*NET OnLine page (`onetonline.org/search/tech/example?e=<tool>`; all 220 checked, HTTP 200) instead of the
  database download page. That page shows O*NET's current data; our cards come from database 31.0, so counts
  can differ a little. The URL pattern is observed, not documented as stable by O*NET.
- One model, one machine. A small model (`qwen2.5:7b`) scored much lower, mostly because it does not cite.
