# Lesson 5: Sparse (BM25) + dense = hybrid search with RRF (2026-12-09)

Goal: fix the misses where meaning-search loses an exact word ("SQL", "Linux"). Add keyword search, merge the
two result lists, and measure whether it actually helps.

Run from the repo root. Needs Qdrant up (`docker compose up -d`), Ollama with `bge-m3`, and `cards.jsonl`.

---

## 1. Terms

- **Sparse vector**: `{word_id: weight}` for only the words in the text. Compare the dense vector, which always
  has 1024 numbers that each mix many meanings. Sparse = keywords, dense = meaning.
- **BM25**: the classic keyword score, used by search engines for decades. For each query word in a document:
  - **IDF** (inverse document frequency): rare words count more. "sql" is in few cards, "database" in many.
  - **TF saturation** (`k1` = 1.2): a word repeated 5 times helps more than once, but not 5x more.
  - **Length normalisation** (`b` = 0.75): a long card that mentions a word once counts less than a short one.
  We compute TF and length per card (`src/pathway_atlas/sparse.py`); Qdrant adds IDF (`Modifier.IDF`).
- **Tokenizer**: turns text into words. Ours lowercases, keeps `c++` and `c#` intact, and drops ~40 stopwords
  ("the", "what", "must"). It does **no stemming**, so "routers" and "routing" are different words.
- **Hybrid search**: run dense and sparse, then merge the two ranked lists.
- **RRF** (Reciprocal Rank Fusion): each card gets `weight / (60 + rank)` from each list, added up. It uses
  only *ranks*, never raw scores. That matters because cosine scores (0..1) and BM25 scores (0..20+) aren't
  comparable. **Weighted RRF** gives one list more say.
- **Title boost**: repeat the card title in the BM25 text so title words count more (a cheap version of "BM25F",
  which weights fields separately).
- **Prefetch**: Qdrant's way of running several searches (here dense top 100 + sparse top 100) and fusing them
  in one request. The kind filter goes into each prefetch.

## 2. Throwaway experiment (by hand, 4 cards)

The query was "strong SQL skills database". IDF: `sql` 1.20, `database` 0.69 ("database" is in 3 of the 4 cards).
BM25 put the SQL tool card first. Dense (pretend) put "maintain database performance" first. RRF with k=60
gave B 0.0325 vs A 0.0323: a card that is high in *both* lists wins, and a single #1 isn't enough.

## 3. Commands

```bash
uv run pathway-atlas index                     # rebuilds with 2 vectors per card: "dense" + "bm25"
uv run pathway-atlas search "Linux command line" --mode sparse     # dense | sparse | hybrid (default)
uv run pathway-atlas eval-retrieval -m bge-m3 --backend qdrant --mode dense --mode sparse --mode hybrid
uv run python docs/lessons/05-hybrid/sweep.py  # title boost x RRF weights table (temporary collections)
```

## 4. Results (gold set v0, bge-m3)

First attempt, plain RRF (equal weights, no title boost):

| | hit@1 | hit@5 | recall@10 | MRR | posting recall@10 |
|---|---|---|---|---|---|
| dense | 0.86 | 0.96 | 0.75 | 0.91 | 0.59 |
| sparse (BM25) alone | 0.29 | 0.75 | 0.51 | 0.49 | 0.46 |
| hybrid, equal RRF | 0.71 | 0.96 | 0.77 | 0.84 | 0.70 |

Hybrid found more right cards but **got the top result wrong more often**. Equal RRF let a weak keyword list push
good dense answers down. Why BM25 was weak (from `-v`):
1. **Generic words**: "Working *knowledge* of Linux *command line required*" matched random ESCO descriptions.
2. **O\*NET job cards list tools**: "Docker and Kubernetes" matched *job* cards listing both, not the Docker card.
3. **No stemming**: "routers" ≠ "routing", "containerize" ≠ "container".

Sweep (`sweep.py`), title boost x weights (dense, sparse):

| setting | hit@1 | recall@10 | MRR | posting recall@10 |
|---|---|---|---|---|
| sparse, title+2 | 0.46 | 0.56 | 0.63 | 0.53 |
| hybrid (1, 1), title+2 | 0.75 | 0.79 | 0.86 | 0.73 |
| hybrid (1, 0.5), title+2 | 0.82 | 0.78 | 0.90 | 0.70 |
| **hybrid (1, 0.3), title+2** | **0.86** | **0.81** | **0.91** | **0.70** |
| hybrid (1, 0.2), title+2 | 0.86 | 0.80 | 0.91 | 0.66 |

**Chosen default: hybrid, title+2, weights (1, 0.3).** It keeps dense's top-1 quality, raises recall@10
0.75 -> 0.81, and raises posting recall@10 0.59 -> 0.70. The neighbouring settings give similar numbers, so it
isn't a lucky pick, but it *was* tuned on the same 28 questions. Re-check it on gold set v1 (new questions).

With the oracle kind filter (from Lesson 4): hybrid hit@1 0.89, recall@10 0.85 vs dense 0.93 / 0.81. That's one
question lost at #1 in exchange for more right cards in the top 10. A reranker (2f) is the tool for top-1 order.

## 5. What to remember

- Hybrid isn't automatically better. Plain RRF made top-1 *worse* here. Measure, and tune the weights.
- Keyword search earns its place on exact tokens (product names, acronyms), not on natural-language questions.
- Every knob tuned on the gold set can overfit it. Keep a list of tuned knobs and re-check on new questions:
  `TITLE_REPEAT`, `RRF_WEIGHTS` in `src/pathway_atlas/store.py`.
- Ideas not tried (each needs measuring): stemming, removing the tool list from O\*NET job cards in the BM25 text
  only, more stopwords ("knowledge", "experience", "required" are posting filler).

## 6. Check questions (answer in chat)

1. Why does RRF use ranks instead of adding the cosine score and the BM25 score?
2. "database" appears in many cards. What does IDF do to its weight, and why is that good?
3. Equal-weight hybrid made hit@1 worse but recall@10 better. Explain how both can happen at once.
4. We picked weights (1, 0.3) using the gold set. What is the risk, and how do we check for it?
