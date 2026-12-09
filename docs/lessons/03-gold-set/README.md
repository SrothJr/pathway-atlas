# Lesson 3: Gold set and retrieval scoring (2026-12-09)

Goal: stop judging search by eye. Write down questions with known right answers once, then score any change
(new model, new chunking, hybrid search, reranker) with the same numbers. Use it to pick the embedding model.

Run from the repo root. Needs Ollama with `bge-m3` and `nomic-embed-text`, and `data/processed/cards.jsonl`
(`uv run pathway-atlas build-cards`).

---

## 1. Terms

- **Gold set** (also "eval set", "ground truth"): questions plus the answers a careful human accepts. Ours is
  `eval/gold_v0.yaml`: 28 synthetic questions written by hand. 15 are skill lookups, 7 are occupation
  questions, and 6 are paste-a-posting snippets in BD job-ad style.
- **Relevance judgement**: the list of cards that count as correct for one question. A question can have several
  (ESCO and O*NET often both describe "Git" or "database administrator").
- **hit@k**: share of questions with at least one right card in the top k.
- **recall@10**: share of a question's right cards that appear in the top 10, averaged over questions. This matters
  for postings: "PHP, MySQL, Git" should surface all three, not just one.
- **MRR** (mean reciprocal rank): average of 1/rank of the first right card (see Lesson 2).
- **Brute-force search**: compare the question against every card. Fine for 957 cards; Qdrant (2d) does the same
  job fast for millions, with filters.
- **Query/document prefixes**: some embedding models were trained with a label in front of the text.
  nomic-embed-text expects `search_query: ` on questions and `search_document: ` on cards; bge-m3 needs none.
  The scorer adds them automatically (`src/pathway_atlas/embed.py`).

## 2. Commands

```bash
uv run pathway-atlas eval-retrieval                 # all models, summary table
uv run pathway-atlas eval-retrieval -m bge-m3 -v    # one model, rank per question + top 3 when wrong
uv run python docs/lessons/03-gold-set/bangla_check.py   # side check: 4 Bangla questions
```

Embeddings are cached in `data/cache/embed/` (gitignored), so re-runs take about a second. Undo: delete that folder.

## 3. Results (gold set v0, 28 questions)

| model | hit@1 | hit@5 | recall@10 | MRR | dims | embed 957 cards |
|---|---|---|---|---|---|---|
| bge-m3 | 0.86 | 0.96 | 0.75 | 0.91 | 1024 | ~22 s |
| nomic-embed-text (with prefixes) | 0.89 | 0.96 | 0.76 | 0.92 | 768 | ~7 s |
| nomic-embed-text (no prefixes) | 0.89 | 0.96 | 0.76 | 0.93 | 768 | ~7 s |

How to read it: on 28 questions, one question moves hit@1 by 0.036. All three rows are within one question of
each other, so **on English this is a tie**. Treat a difference as real only if it would survive moving 2 or 3
questions. The prefixes didn't matter here either.

Bangla side check (4 synthetic Bangla questions, English cards):

| model | right card in top 3 |
|---|---|
| bge-m3 | 4 / 4 (rank 1 every time) |
| nomic-embed-text | 0 / 4 (noise: "AJAX", "Nexpose", ...) |

nomic-embed-text was trained on English only, and bge-m3 is multilingual. The project plans Bangla, so the choice
is **bge-m3** (recorded in `docs/DECISIONS.md`). It is slower to embed (~22 s vs ~7 s for all cards), but that is
a one-time cost per rebuild.

## 4. What the misses teach (bge-m3, `-v`)

- **Wrong card type**: "Job testing software to find bugs" ranks the *skills* "debug software" and "execute
  software tests" above the *occupation* "software tester". There are 642 skill cards and 99 occupation cards,
  so skills crowd out jobs. Fix later: a metadata filter on `kind` (Qdrant, 2d) or a reranker (2f).
- **Exact words lose to similar meaning**: "Strong SQL skills: joins, subqueries" gives "maintain database
  performance" before the SQL card. Keyword search (BM25, 2e) should catch the exact token "SQL".
- **Multi-requirement postings**: recall@10 on postings is only ~0.59. One vector for a whole posting blurs
  "PHP + MySQL + Git" into "web-ish". Fix later: split the posting into requirements and search each one
  (that becomes the `analyze_job_requirements` tool in Phase 3).

## 5. Rules for the gold set

1. Questions are synthetic, written by us, never copied from real postings. The file says `synthetic: true`.
2. Judge relevance *before* looking at any model's output where possible.
3. If a run reveals a card a human would accept but we forgot, add it **and log it in the changelog** at the top
   of the file. Never add an answer *because* it makes one model win. (After the first run we added 3: SQL ->
   "operate relational database management system", AWS -> CloudFormation, PHP posting -> GitHub.)
4. When the gold set changes, numbers from older versions are no longer comparable. Bump `version` for big changes.

## 6. Check questions (answer in chat)

1. A model scores hit@1 0.86 vs another's 0.89 on 28 questions. Is that a real difference? Why or why not?
2. Why is recall@10 more useful than hit@1 for the paste-a-posting questions?
3. We added "GitHub" as a right answer after seeing a model return it. When is that OK, and when is it cheating?
4. Why did we pick bge-m3 even though nomic-embed-text tied and embeds 3x faster?
