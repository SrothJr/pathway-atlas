# Lesson 1: Embeddings and vector search (2026-12-09)

## Terms
- **Embedding**: a model maps text to a fixed-length list of numbers (vector). Similar meaning -> similar direction.
  nomic-embed-text gives 768 numbers, bge-m3 gives 1024.
- **Cosine similarity**: cosine of the angle between two vectors. 1 = same direction, ~0 = unrelated.
  It is just `dot(a, b) / (|a| * |b|)`; see `cosine()` in `demo.py`.
- **Vector search**: embed all documents once (indexing), embed the query per question, rank documents by
  similarity, return top-k. A vector DB (Qdrant, Phase 2) does this fast at scale.
- **Context window**: the max text an LLM reads per request. We retrieve a few relevant chunks instead of
  sending everything, so retrieval quality caps answer quality. That is the "R" in RAG.
- **Query/document prefixes**: some models (nomic-embed-text) were trained with `search_query:` /
  `search_document:` prefixes and work worse without them. bge-m3 needs none. Always check the model card.

## Experiment
`python3 docs/lessons/01-embeddings/demo.py` (stdlib only; 10 SYNTHETIC docs, 4 queries, 2 models + keyword baseline).

## What we saw
1. **Paraphrases**: "write code for a living" -> software developer doc ranked first by both models, while the
   keyword baseline found nothing meaningful (ties at 0.125 on words like "a"/"for").
2. **Exact terms**: "CSE-101" -> keyword overlap scored a perfect 1.0. Embeddings also got it here, but on a big
   corpus with many similar codes they often blur them. This is why Phase 2 uses hybrid (dense + keyword) search.
3. **Scores are relative, not absolute**: nomic's top-3 for the hospital query were 0.551 / 0.539 / 0.527, so the
   right answer barely beat accountancy. Scales also differ by model (bge-m3 scores run lower). Never use a fixed
   "0.5 = relevant" rule across models; compare rankings.
4. **Vector search always returns something**: top-k gives k results even when none are relevant. Later we need
   reranking and/or "I don't know" handling.
5. **Model differences**: for the hospital query, bge-m3 put "medical college" second (sensible); nomic put
   accountancy second. For "numbers and money", bge-m3 surfaced accountancy at #3; nomic missed it.

## Not decided
10 sentences is far too small to choose an embedding model. The choice waits for a gold evaluation set (Phase 2/6).
bge-m3 is the early favourite (better rankings here, multilingual for later Bangla, also supports sparse vectors).

## Try yourself
- Add a query in Bangla and see which model copes (bge-m3 is multilingual; nomic is English-focused).
- Remove the nomic prefixes in `PREFIX` and compare scores.
- Add a near-duplicate doc ("Diploma in Nursing ... four-year") and watch the ranking.

## Undo system changes
Two models pulled into Ollama on the Windows host: `ollama rm nomic-embed-text` and `ollama rm bge-m3`
(~0.3 GB and ~1.2 GB).
