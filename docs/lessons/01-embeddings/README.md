# Lesson 1: Embeddings and vector search (2026-12-09)

Goal: understand how a computer can find the passage that *means* the same as a question, even when the
words are different. This is the first building block of RAG (retrieval-augmented generation), which is what
Pathway Atlas is built on.

All commands below are run from the repo root (`~/projects/pathway-atlas`). Every output shown was produced by
running that exact command. Your numbers may differ slightly in the last digits.

---

## 0. Setup check

The demo needs Ollama (on the Windows host) and two embedding models. Check that both are present:

```bash
curl -s http://localhost:11434/api/tags | jq -r '.models[].name' | grep -E 'nomic|bge'
```

You should see `nomic-embed-text:latest` and `bge-m3:latest`. If either is missing:

```bash
curl http://localhost:11434/api/pull -d '{"model":"bge-m3","stream":false}'
```

The demo script is `docs/lessons/01-embeddings/demo.py`. It uses only the Python standard library, so there is
nothing to install. To see its options:

```bash
python3 docs/lessons/01-embeddings/demo.py --help
```

| Option | What it does |
|---|---|
| `-q "text"` | Ask your own question. Repeat it for several questions. Without it, 4 built-in questions run. |
| `-m bge-m3` or `-m nomic-embed-text` | Run only one model. Default: both. |
| `--add-doc "text"` | Add an extra document to the 10 built-in ones. Can be repeated. |
| `--no-prefix` | Turn off nomic's special prefixes (see section 6). |
| `-k 5` | Show the top 5 results instead of the top 3. |

The 10 built-in documents are **synthetic**: short sentences written for this lesson, not real facts.

---

## 1. The problem we are solving

Pathway Atlas will hold hundreds of documents about careers, courses and qualifications. A student asks:

> "How can I work in hospitals caring for patients?"

The best document says *"Diploma in Nursing: a three-year program after HSC..."*. It does not contain the
words "hospital", "caring" or "patients". A search that only matches words will miss it. We need a search that
matches **meaning**. Embeddings make that possible.

---

## 2. Embeddings: text turned into numbers

An **embedding model** reads a piece of text and outputs a fixed-length list of numbers called a **vector**.
The model was trained on huge amounts of text so that **texts with similar meaning get similar vectors**.

### A toy example you can picture

Imagine a tiny model that outputs only 2 numbers: *how much is this about health?* and
*how much is this about technology?*

| Text | Vector `[health, tech]` |
|---|---|
| "Diploma in Nursing ..." | `[0.9, 0.1]` |
| "Becoming a software developer ..." | `[0.1, 0.9]` |
| "Health informatics: hospital IT systems" | `[0.45, 0.55]` |
| Question: "work in hospitals caring for patients" | `[0.8, 0.2]` |

Draw these as arrows on graph paper. The question's arrow points almost the same way as the nursing arrow,
and far from the software arrow. "Similar meaning" has become "similar direction". That is the whole idea.

### Real models

Real models use far more numbers. `nomic-embed-text` outputs **768** and `bge-m3` outputs **1024**. The
individual numbers have no human-readable meaning ("number 37 = health" is not a thing). Only the overall
direction matters. You can look at a real vector by calling Ollama directly:

```bash
curl -s http://localhost:11434/api/embed \
  -d '{"model":"bge-m3","input":"I want to become a nurse"}' \
  | jq '{numbers: (.embeddings[0] | length), first5: .embeddings[0][:5]}'
```

```
{ "numbers": 1024, "first5": [-0.060096443, 0.023567747, -0.035801865, 0.00821695, -0.016540552] }
```

This is the same call `embed()` makes inside `demo.py`.

---

## 3. Cosine similarity: measuring "same direction"

To compare two vectors we use **cosine similarity**: the cosine of the angle between the two arrows.

| Angle between arrows | Cosine | Meaning |
|---|---|---|
| 0° (same direction) | 1.0 | same meaning |
| 90° (perpendicular) | 0.0 | unrelated |
| 180° (opposite) | -1.0 | opposite (rare with real text models) |

The formula is: multiply matching numbers and add them up (the *dot product*), then divide by the two
lengths:

```
cosine(a, b) = (a1*b1 + a2*b2 + ...) / (length(a) * length(b))
length(a)    = sqrt(a1² + a2² + ...)
```

Worked example with the toy vectors, question `q = [0.8, 0.2]` and nursing `n = [0.9, 0.1]`:

```
dot       = 0.8*0.9 + 0.2*0.1        = 0.72 + 0.02 = 0.74
length(q) = sqrt(0.64 + 0.04)        = 0.825
length(n) = sqrt(0.81 + 0.01)        = 0.906
cosine    = 0.74 / (0.825 * 0.906)   = 0.991   -> very similar
```

Check it, and the other toy documents, with the demo's own `cosine()` function:

```bash
python3 -c "
import sys; sys.path.insert(0, 'docs/lessons/01-embeddings'); from demo import cosine
q = [0.8, 0.2]
print('nursing    ', round(cosine(q, [0.9, 0.1]), 3))
print('software   ', round(cosine(q, [0.1, 0.9]), 3))
print('health IT  ', round(cosine(q, [0.45, 0.55]), 3))
"
```

```
nursing     0.991
software    0.348
health IT   0.802
```

The mixed "health IT" document lands in between, as you would expect.

**Why divide by the lengths?** So that only direction counts, not size. Try it:

```bash
python3 -c "
import sys; sys.path.insert(0, 'docs/lessons/01-embeddings'); from demo import cosine
print(cosine([3, 4], [6, 8]))   # same direction, double length -> 1.0
print(cosine([1, 0], [0, 1]))   # perpendicular                -> 0.0
print(cosine([1, 0], [-1, 0]))  # opposite                     -> -1.0
"
```

---

## 4. Vector search: putting it together

Vector search has two steps:

1. **Indexing (done once):** embed every document and store the vectors.
   In `demo.py`: `doc_vecs = embed(model, docs)`.
2. **Querying (done for every question):** embed the question, compute its cosine with every stored document
   vector, sort, and return the best **top-k** (k = how many results you want).
   In `demo.py`: `q_vec = embed(model, [query])`, then `cosine(q_vec, v)` for each document.

Run it with the hospital question:

```bash
python3 docs/lessons/01-embeddings/demo.py -m bge-m3 -q "how can I work in hospitals caring for patients?"
```

```
Q: how can I work in hospitals caring for patients?
  vector search (cosine):
     0.455  Diploma in Nursing: a three-year program after HSC with a science back
     0.440  Medical college admission depends on an entrance test after HSC scienc
     0.436  Electricians can start with a short vocational course and an apprentic
  keyword overlap:
     0.111  Electricians can start with a short vocational course and an apprentic
     0.111  Diploma in Nursing: a three-year program after HSC with a science back
     0.111  Course code CSE-101 introduces programming fundamentals in C.
```

Vector search puts nursing first and medical college second, which is exactly right, with no shared words.

Here we compare the question against all 10 documents one by one. With a million documents that becomes too
slow, so a **vector database** (Qdrant, in Phase 2) stores the vectors in a clever index that finds the closest
ones quickly. The idea stays the same.

---

## 5. Keyword search: the baseline we compare against

The demo also prints a deliberately simple **keyword overlap** score: *what fraction of the question's words
appear in the document?* For the hospital question it only matched filler words, "in" or "can" (1 of 9
words = 0.111), so its ranking is meaningless.

Keyword search does have one real strength: **exact terms** such as course codes, institution names and
acronyms.

```bash
python3 docs/lessons/01-embeddings/demo.py -m bge-m3 -q "CSE-101"
```

Keyword overlap gives the CSE-101 document a perfect 1.000. Vector search also finds it (0.670) here, but in a
real corpus with dozens of similar codes (CSE-101, CSE-102, EEE-101, ...) embeddings tend to blur them, because
the codes look alike in meaning. That is why Phase 2 uses **hybrid search**: run both and merge the results.
Real keyword search uses a better formula called BM25 (it ignores filler words and rewards rare words), which we
will meet in Phase 2.

---

## 6. Query and document prefixes

Some models were trained with labels in front of the text. `nomic-embed-text` expects `search_query: ` before
questions and `search_document: ` before documents. `bge-m3` needs nothing. You find this on the model's
documentation page ("model card"). Compare nomic with and without prefixes:

```bash
python3 docs/lessons/01-embeddings/demo.py -m nomic-embed-text -q "how can I work in hospitals caring for patients?"
python3 docs/lessons/01-embeddings/demo.py -m nomic-embed-text --no-prefix -q "how can I work in hospitals caring for patients?"
```

| | #1 | #2 | #3 |
|---|---|---|---|
| with prefixes | Nursing 0.551 | Accountancy 0.539 | Data analysts 0.527 |
| without | Nursing 0.482 | Garment 0.463 | Medical college 0.460 |

Nursing stays first, but the lower places change and every score shifts. Lesson: a small detail of how you
call the model changes results, so we must *measure* instead of guessing (see section 9).

---

## 7. Context window: why we retrieve at all

An LLM (the model that writes answers, for example qwen3) can only read a limited amount of text per request.
That limit is its **context window**, measured in tokens (pieces of words, roughly 3/4 of a word each).
Even a large window cannot hold a whole library, and long inputs are slow and make the model lose focus.

So RAG works in two stages:

1. **Retrieve** the few most relevant passages (this lesson).
2. **Generate**: give only those passages plus the question to the LLM and ask it to answer, citing them.

If retrieval returns the wrong passages, the LLM cannot give a good answer, however smart it is.
**Retrieval quality limits answer quality.** That is why we start here.

---

## 8. Experiments to try (exact commands)

Run each one, look at the output, and check whether you agree with the note.

### 8a. Paraphrase: same meaning, different words

```bash
python3 docs/lessons/01-embeddings/demo.py -q "I want to write code for a living"
```

Both models put "Becoming a software developer" first (nomic 0.695, bge-m3 0.588). Keyword overlap
matched only "a" in most documents (and "code" in "Course code CSE-101"). Everything ties at 0.125, so it
cannot tell the documents apart.

### 8b. Bangla question, English documents

```bash
python3 docs/lessons/01-embeddings/demo.py -q "আমি নার্স হতে চাই" -q "আমি প্রোগ্রামার হতে চাই"
```

("I want to be a nurse", "I want to be a programmer".)

| Question | nomic-embed-text #1 | bge-m3 #1 |
|---|---|---|
| নার্স (nurse) | Medical college 0.462 (wrong, nursing only 3rd) | **Nursing 0.545** |
| প্রোগ্রামার (programmer) | Garment industry 0.475 (wrong) | **Software developer 0.658** |

`bge-m3` is **multilingual**: a Bangla question and an English document with the same meaning get similar
vectors. `nomic-embed-text` is English-focused. Keyword overlap scores 0 everywhere because no words are shared.
This matters for the later Bangla phase.

### 8c. Typos

```bash
python3 docs/lessons/01-embeddings/demo.py -m bge-m3 -q "how to bcome a nurce"
```

bge-m3 still finds Nursing first (0.558, clearly ahead of 0.484). Keyword overlap misses it completely, because
"nurce" is not "nursing".

### 8d. A question nothing answers

```bash
python3 docs/lessons/01-embeddings/demo.py -m bge-m3 -q "best biryani recipe"
```

Vector search still returns 3 results (software developer 0.298, ...). **Top-k always returns k results, even
when none are relevant.** Notice the scores are much lower than the ~0.5-0.7 of real matches. Later we will need
a reranker and/or an "I don't have information on that" rule, so the system does not answer from irrelevant
passages.

### 8e. Near-duplicate documents

```bash
python3 docs/lessons/01-embeddings/demo.py -m bge-m3 \
  --add-doc "Diploma in Nursing: a four-year program after HSC with a science background." \
  -q "how can I work in hospitals caring for patients?"
```

The "three-year" and "four-year" versions score 0.455 and 0.460, almost identical. **Embeddings capture topic,
not small factual details.** If two sources disagree on a number, vector search will not tell you which is
correct. This is one reason every answer in Pathway Atlas must cite its source and date.

### 8f. Your own

```bash
python3 docs/lessons/01-embeddings/demo.py -k 5 -q "your question here"
python3 docs/lessons/01-embeddings/demo.py -m bge-m3 --add-doc "your document" -q "your question"
```

---

## 9. Takeaways for the project

1. **Scores are relative, not absolute.** Each model has its own scale (bge-m3 scores run lower than nomic's),
   and a correct match can win by a tiny margin (0.551 vs 0.539). Compare rankings, not a fixed "0.5 = relevant".
2. **Embeddings handle paraphrases, typos and other languages; keywords handle exact terms.** Use both (hybrid).
3. **Top-k never says "nothing found".** We need reranking and refusal handling.
4. **Embeddings blur facts.** Citations and source dates are required.
5. **Measure, don't guess.** Ten sentences cannot pick a model. The embedding model decision waits for a gold
   evaluation set (a list of questions with known correct documents, built in Phase 2/6). bge-m3 is the early
   favourite: better rankings here, multilingual, and it can also produce keyword-style ("sparse") vectors.

---

## 10. Undo system changes

Two models were pulled into Ollama on the Windows host (~0.3 GB and ~1.2 GB). To remove them, run in Windows:

```
ollama rm nomic-embed-text
ollama rm bge-m3
```
