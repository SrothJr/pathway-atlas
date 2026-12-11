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
| sparse only (keyword, BM25-style) | 0.39 | 0.79 | 0.60 | 0.58 |
| dense only (`bge-m3` embeddings) | 0.67 | 0.94 | 0.77 | 0.79 |
| **hybrid** (dense + sparse, weighted RRF) | **0.70** | **0.94** | **0.79** | **0.81** |
| hybrid + kind filter (upper bound: answer kind known) | 0.85 | 0.97 | 0.84 | 0.90 |

- **hit@1** = right card ranked first; **MRR** = mean of 1/rank of the first right card; **recall@10** = share of
  all right cards in the top 10 (matters for postings, which need several skills).
- The MCP tools apply the kind filter by purpose (e.g. `check_prerequisites` searches skills only), so real tool
  calls sit between the hybrid and kind-filter rows. Search takes about 14 ms per question.
- **Regression to look into:** when first measured (Lesson 8, before the map grew to 970 cards) the same set
  gave hybrid hit@1 0.79 and kind filter 0.94. More cards mean more near-duplicates competing for rank 1.
  hit@5 stayed high (0.94), so the right card is usually close. Re-tuning has to happen on the dev set, not here.
- Reproduce: `uv run pathway-atlas eval-retrieval --gold eval/gold_v1.yaml -m bge-m3 --backend qdrant --mode hybrid`

## 2. Agent: does it use the tools and stay grounded?

Gold sets `eval/agent_gold_dev.yaml` (16 cases) and `eval/agent_gold_test.yaml` (10 cases, held out): career
questions and pasted postings, plus out-of-scope questions it must decline (e.g. salary in Dhaka).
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

**Result:** dev **16/16**, test **10/10**, the same in each of 3 runs (`--repeat 3`). Each run first unloads the
model, because answers turned out to depend on the loaded model's state (Lesson 28). Median time 4 s per question,
slowest 17.5 s.

How the score got here (same test set throughout): 7/10 with an early prompt → 8/10 after prompt v3 and a code
guard (Lesson 20) → 10/10 after filling gaps in the skill map and adding a repair turn.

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
  dropped from 15 to 11 with no code change (Lesson 30). Now checked before every eval.

## 5. Limits: read these numbers carefully

- **Small sets.** 10 test cases means one case = 10 points. Treat 1–2 case differences as noise.
- **The checks are behavioral, not quality.** They test tools, citations, invented URLs and declines. They do not
  test whether each sentence is supported by the cited source (faithfulness), or whether the advice is good.
  That needs an LLM judge or human grading (planned, Phase 6).
- **The safety net does real work.** In dev, the repair turn rewrote 24 of 48 first drafts; in test, 6 of 30. The
  model alone is weaker than the final scores. Drafts are logged (`first_draft`) and measured separately.
- **Test-set reuse.** The test set has been measured many times across sessions. We never tuned on its score,
  but repeatedly reading its failures leaks some information. A fresh held-out set is the next step.
- **Some citations are generic** (for example the O*NET database page). They pass `cited`, but a reader cannot
  check the specific claim from them.
- One model, one machine. A small model (`qwen2.5:7b`) scored much lower, mostly because it does not cite.
