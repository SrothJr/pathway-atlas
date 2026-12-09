# Lesson 2: Chunking and metadata (2026-12-09)

Goal: understand why *what text you embed* matters as much as which model you use, and build the project's
first ingest step: raw ESCO/O*NET records -> cards.

Run everything from the repo root. Needs Ollama with `bge-m3`, and the raw data
(`uv run pathway-atlas fetch esco`, `uv run pathway-atlas fetch onet`).

---

## 1. Terms

- **Chunk**: one piece of text that gets its own embedding and can be retrieved on its own. Search never
  returns "half a chunk", so the chunk is the unit of retrieval *and* the unit of citation.
- **Chunking**: deciding where chunks start and end. For long prose (a PDF) you split by headings, paragraphs or
  a fixed size with some overlap. For structured data (our case) you decide which fields form one chunk.
- **Card**: our name for a chunk built from a structured record: title first, then other names, a description
  and relationships, written as short labeled lines.
- **Metadata**: structured fields stored *next to* the text but not embedded: ids, codes, license, URL, full lists.
  Used for filtering ("only ESCO"), citing (URL, attribution) and tools ("all jobs needing this skill").
- **hit@k**: share of questions where a right answer is in the top k results. **MRR** (mean reciprocal rank):
  average of 1/rank of the first right answer (rank 1 -> 1.0, rank 2 -> 0.5, rank 4 -> 0.25).

## 2. The experiment

`docs/lessons/02-chunking/demo.py` embeds the same 71 occupations + 642 skills three ways and asks 10
posting-style questions (synthetic, written for this lesson) with known right answers:

| Strategy | Occupation text | Skill text |
|---|---|---|
| `raw` | description only | description only |
| `cards` | title, other names, ISCO code, description, essential skills | title, type, other names, description, which jobs need it |
| `big` | like `cards` but listing all skills (avg 225 words instead of 117) | same as `cards` |

```bash
python3 docs/lessons/02-chunking/demo.py --show cards   # see what the chunks look like
python3 docs/lessons/02-chunking/demo.py                # results table (first run embeds ~2,100 chunks, ~1 min)
python3 docs/lessons/02-chunking/demo.py -v             # per-question ranks and top-3 hits
```

Result (bge-m3):
```
strategy  hit@1  hit@5    MRR  avg words   ranks per question
raw         40%    80%   0.60         26   [1, 3, 26, 1, 1, 2, 1, 9, 2, 2]
cards       80%   100%   0.88         63   [1, 1, 1, 1, 1, 1, 1, 4, 1, 2]
big         80%   100%   0.88         73   [1, 1, 1, 1, 1, 1, 1, 4, 1, 2]
```

## 3. What we learned

1. **Put the title first.** "Which roles need knowledge of cloud platforms?" ranked the right skill 26th with
   `raw` and 1st with `cards`. The description of "cloud technologies" barely says "cloud"; the title does.
2. **Other names matter.** "SQL" exists in our ESCO slice only as an alternative name of "database management
   systems". Without the "Also called" line, a question about SQL can't match it by name.
3. **Look at the data before trusting it.** 37 ESCO programming-language skills share one description that
   differs only in the last word ("...programming paradigms in Haskell" / "...in JavaScript"). Their embeddings
   are near-identical; only the title separates them. Keyword search (BM25, lesson 3) will help here.
4. **Long chunks did not hurt at this size.** Doubling occupation cards to ~225 words changed nothing. Dilution
   shows up with much longer chunks. Still, we keep text short and move long lists into metadata.
5. **The answer key can be wrong.** For "a job protecting company systems from hackers", `cards` ranked
   "cyber security" and the occupation "ethical hacker" above our expected answers. Those are good answers we
   forgot to list. Building a gold set (step 2c) needs care, and 10 questions are too few to decide anything.
6. **Sources complement each other.** ESCO has no "Git" or "Linux" skill in our slice; O*NET's tools table does,
   with "Hot Technology" and "In Demand" flags per job. So we make O*NET tool cards too.

## 4. The project code

`uv run pathway-atlas build-cards` (code: `src/pathway_atlas/ingest/cards.py`) writes
`data/processed/cards.jsonl` (gitignored, derived from third-party data). One JSON object per line:

```
id, kind (occupation|skill|tool), title, text (embedded), source_id, url, license, attribution, metadata
```

First build: 957 cards (ESCO: 71 occupations, 642 skills; O*NET: 28 occupations, 216 tools), avg 59 words, max 256.
ESCO group 352 (broadcasting technicians) is dropped here.

Two bugs caught while building it, both worth remembering:
- O*NET files use Windows line endings, so the last column read as `"Y\r"`, not `"Y"`. A shell count said 0
  in-demand tools. Python's csv module with `newline=""` handles this.
- Tool ids are made from names: "C", "C#" and "C++" all became `c`. A duplicate-id check stopped the build;
  symbols are now spelled out (`c-plus-plus`, `c-sharp`).

## 5. Check yourself

1. Why does a skill card start with the skill's title instead of its description?
2. Where should the full list of 63 optional skills of "software developer" go: the text or the metadata? Why?
3. A question has right answers at ranks 2 and 7. What is its reciprocal rank?
4. Why would two near-identical texts (Haskell / JavaScript) be a problem for dense search, and what kind of
   search could tell them apart?
