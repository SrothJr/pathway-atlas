# Lesson 7: Cited answers (the "G" in RAG) (2026-12-09)

Goal: turn retrieved cards into a short answer where every claim points to a numbered source, check those
citations in code, and pick the local generation model by measurements.

Run from the repo root. Needs Qdrant up with the index built, and Ollama with `bge-m3` and `qwen3.6:35b`.

---

## 1. Terms

- **RAG** (retrieval-augmented generation): retrieve relevant text first, then let a language model answer
  *from that text* instead of from its memory. Phases 2a-2f built the retrieval; this lesson adds generation.
- **Grounding**: the answer is based only on the given sources. Our system prompt says to answer ONLY from the
  numbered sources, and if something is missing, to say it is "not covered by the sources".
- **Citation**: `[n]` after a claim = "source n supports this". The sources are the cards we retrieved, each
  carrying URL, license and attribution in its payload (Lesson 4), so the reference list is built by code, not
  by the model.
- **Citation check** (mechanical): every `[n]` must be a source we actually gave (no made-up numbers), and
  sentences without `[n]` get flagged. This is cheap and exact, but it can't tell whether source n *really says*
  what the sentence claims. That's **faithfulness**, checked later with an LLM judge (Ragas, Phase 6).
- **Thinking off**: qwen3 models can "think" (write hidden reasoning) before answering. We set `think: false`
  for short, fast answers.
- **temperature 0**: always pick the most likely next word, so answers are as repeatable as possible.

## 2. Throwaway experiment (one posting, top 6 hybrid cards, three models)

| model | time | what happened |
|---|---|---|
| qwen2.5:7b | 4 s | OK, but said "learn Laravel" with no source (Laravel is in no card) |
| qwen3.6:35b | 1.2 s | fast, but misread the question ("you already possess...") |
| qwen3:32b | 21 s incl. loading | best answer; also mentioned Laravel without a source |

Two fixes went into the project code:
1. **Prompt rules**: cite after every claim; add nothing that isn't in the sources; say "not covered" instead.
   For job postings: list skills/tools to learn and occupations that fit.
2. **Mixed-kind retrieval**: the top 6 hits were all skills/tools, so "which jobs fit" had nothing to cite.
   Now `retrieve()` runs two hybrid searches with kind filters: top 6 skills+tools, then top 3 occupations.

## 3. Commands

```bash
uv run pathway-atlas ask "Junior Software Engineer (PHP/Laravel). Must know PHP, MySQL, Git. What should I learn?"
uv run pathway-atlas ask "..." --llm qwen3:32b        # other Ollama model
uv run pathway-atlas ask "..." --rerank 10            # reranker toggle (slower, off by default; Lesson 6)
uv run pathway-atlas eval-answers --llm qwen3:32b --llm qwen3.6:35b
```

`ask` prints the answer, the cited sources with URLs, the license attribution lines, and a note when a citation
is invalid or a sentence has no citation. `eval-answers` writes full answers to `data/cache/answers/`
(gitignored, because they quote third-party card text).

## 4. Results (gold set v0, 28 questions, model loaded before timing)

| model | has citation | invalid citation | uncited sentences | sources contain a gold card | cites a gold card | generate s |
|---|---|---|---|---|---|---|
| qwen3:32b | 1.00 | 0.00 | 0.07 | 1.00 | 1.00 | 2.6 |
| **qwen3.6:35b** | 1.00 | 0.00 | **0.01** | 1.00 | 1.00 | **0.9** |

Both pass every mechanical check. To decide, we read five answer pairs:
- qwen3.6:35b is more specific and ties each claim to a source. Its weak spots: it adds "Database
  Administrators" to the PHP posting, and maps "LAN maintenance" to a *network architect*.
- qwen3:32b adds generic advice without sources ("Consider gaining experience with troubleshooting...").

**Default: qwen3.6:35b** (fast, fewest uncited sentences). Out of scope check: "What is the salary of a
software developer in Dhaka?" -> "not covered by the sources", with no invented number.

Operational note: both big models together don't fit in GPU memory at once. While Ollama swapped them, one embed
call returned HTTP 500. `embed()` now retries up to 3 times.

## 5. What to remember

- Retrieval quality limits answer quality. Every gold question had a right card in the sources, and that's
  why every answer could cite one.
- Let code, not the model, produce URLs, licenses and attribution. Models garble links. Code copies them exactly.
- Mechanical checks catch *format* failures. Reading answers catches *sense* failures. You need both until an LLM
  judge (Phase 6) is in place.
- "Not covered by the sources" is a feature: honest gaps beat confident inventions, especially for BD-specific
  facts (salaries, institutes) that the corpus doesn't have yet.

## 6. Check questions (answer in chat)

1. Why does the code, not the model, write the source list with URLs and attribution?
2. An answer passes the citation check (all [n] valid, no uncited sentences). Can it still be wrong? How?
3. Why do we retrieve skills/tools and occupations separately instead of taking the top 9 hits?
4. What should the system do when someone asks about salaries in Dhaka, and why?
