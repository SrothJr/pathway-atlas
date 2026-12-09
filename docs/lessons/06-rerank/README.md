# Lesson 6: Reranking with a cross-encoder (2026-12-09)

Goal: check whether a second, slower model that re-orders the top hits makes the #1 answer right more often,
and whether that is worth the delay.

Run from the repo root. Needs Qdrant up with the index built, Ollama with `bge-m3` and `qwen3-reranker-0.6b`
(built in session 3, recipe in `tools/reranker/README.md`).

---

## 1. Terms

- **Bi-encoder**: question and card are embedded *separately*, then the vectors are compared. Card vectors are
  computed once, so searching 957 (or 10 million) cards is cheap. That's what dense search does.
- **Cross-encoder**: one model reads question *and* card together and outputs a relevance score. It can catch
  things like "the question asks for a job, this card is a skill". The cost is one model call per card per
  question, so it only runs on the top N of a cheaper search.
- **Reranking**: retrieve broadly (hybrid top 100), then re-order the first N with a cross-encoder.
- **LLM yes/no reranker**: Qwen3-Reranker is a small LLM trained to answer "yes" or "no" to "does this Document
  meet the Query?". We don't let it write. We read the probabilities of the next token from Ollama
  (`logprobs`) and use P(yes) / (P(yes) + P(no)) as the score.
- **Instruction**: a sentence in the reranker prompt that tells it what "relevant" means for this task. It
  changes the scores a lot (see below).
- **Rerank depth N**: how many hits get reranked. More N = more chances to rescue a low card, and more delay.

## 2. Throwaway experiment (one question)

"Job testing software to find bugs before release", hybrid top 10, no filter:

- Instruction **generic** ("judge whether the passage helps answer it"): the skill "execute software tests"
  moved to #1 (0.85). True, it *helps*, but the question asked for a job.
- Instruction **strict** ("...an occupation if it asks about a job, a skill or tool if it asks about a
  requirement"): "software tester" moved to #1 (0.99), but almost every card scored 0.84-0.99, even
  "Kali Linux". The scores got squashed together.
- Speed: 165 ms/card on the first (cold) run and 32 ms/card warm. Two runs with the same settings also swapped
  two close cards, so the reranker isn't perfectly repeatable.

## 3. Commands

```bash
uv run pathway-atlas search "Job testing software to find bugs" --rerank 20 -k 3
uv run pathway-atlas eval-retrieval -m bge-m3 --backend qdrant --mode hybrid --rerank 10 [--oracle-kind] [-v]
uv run pathway-atlas eval-retrieval ... --instruct generic        # or strict (default), or your own sentence
uv run python docs/lessons/06-rerank/sweep.py                     # full table below (~5 min)
```

## 4. Results (gold set v0, bge-m3 hybrid, ms = whole query incl. search)

| setting | hit@1 | MRR | recall@10 | occupation hit@1 | ms/question |
|---|---|---|---|---|---|
| hybrid only | 0.86 | 0.91 | 0.81 | 0.71 | ~50 |
| rerank 10, generic | 0.57 | 0.76 | 0.81 | 0.57 | ~320 |
| rerank 20, generic | 0.57 | 0.75 | 0.81 | 0.71 | ~570 |
| rerank 10, strict | 0.79 | 0.87 | 0.81 | 1.00 | ~220 |
| rerank 20, strict | 0.79 | 0.86 | 0.79 | 1.00 | ~540 |
| **hybrid only + kind filter** | **0.89** | **0.95** | **0.85** | **1.00** | **~30** |
| rerank 10, generic + kind | 0.86 | 0.91 | 0.85 | 1.00 | ~300 |
| rerank 10, strict + kind | 0.93 | 0.96 | 0.85 | 1.00 | ~300 |
| rerank 20, strict + kind | 0.93 | 0.96 | 0.86 | 1.00 | ~590 |

(Depth 30 was no better than 20 in any setting; full rows come from `sweep.py`.)

**Conclusion: the reranker stays off by default.**
- With the generic instruction, it makes results clearly *worse*.
- With the strict instruction and no filter, it fixes job questions (occupation hit@1 1.00) but breaks others.
  Overall it's still below plain hybrid.
- With the kind filter (how MCP tools will search), strict reranking gains one question out of 28
  (0.89 -> 0.93). That's within noise, at 10x the delay.
- The kind filter alone does what we hoped the reranker would do (fix job questions), almost for free.

Why it struggles (from `-v`): the 0.6B reranker prefers general cards and surface words.
"MySQL or PostgreSQL" -> "database management systems" above "MySQL". "SQL ... writing reports" ->
"write work-related reports". A small model that judges loosely is a poor second opinion when the first
opinion (bge-m3 + BM25) is already good.

## 5. What to remember

- A reranker isn't automatically an upgrade. Measure it against the *best* cheap pipeline (here: hybrid +
  kind filter), not against the weakest one.
- The instruction is a real setting: it moved hit@1 from 0.57 to 0.79 with the same model.
- Cost is per card per question. Depth 20 = 20 model calls for every search.
- Revisit when: gold set v1 is bigger (one question of difference may then be real), or a stronger reranker is
  available (the fallback in DECISIONS.md: bge-reranker-v2-m3 via a llama.cpp rerank server).

## 6. Check questions (answer in chat)

1. Why can a cross-encoder judge relevance better than a bi-encoder, and why can't we use it to search all cards?
2. The generic instruction ranked "execute software tests" first for a job question. Was the reranker "wrong"?
3. Reranking with the kind filter gained 0.04 hit@1 for ~10x the delay. What would make you turn it on anyway?
4. Why do we compare the reranker against "hybrid + kind filter" and not against plain dense search?
