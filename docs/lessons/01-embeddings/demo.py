"""Lesson 1 throwaway experiment: embeddings + vector search by hand.

THROWAWAY teaching code. Not project code. Standard library only.
Run:  python3 docs/lessons/01-embeddings/demo.py
Needs Ollama at http://localhost:11434 with nomic-embed-text and bge-m3 pulled.

All documents below are SYNTHETIC (written for this lesson, not real facts).
"""

import json
import math
import re
import urllib.request

OLLAMA = "http://localhost:11434/api/embed"

# SYNTHETIC documents. Invented for teaching; do not treat as facts.
DOCS = [
    "Diploma in Nursing: a three-year program after HSC with a science background.",
    "Becoming a software developer: learn Python, data structures, then build projects.",
    "Chartered accountancy requires articleship training and passing professional exams.",
    "Electricians can start with a short vocational course and an apprenticeship.",
    "Graphic design freelancing: build a portfolio with Figma and sell on marketplaces.",
    "Medical college admission depends on an entrance test after HSC science.",
    "Data analysts use SQL, spreadsheets and statistics to answer business questions.",
    "Garment industry merchandisers coordinate buyers, factories and shipping schedules.",
    "Course code CSE-101 introduces programming fundamentals in C.",
    "Teaching at a primary school requires a degree and a teacher training certificate.",
]

QUERIES = [
    "how can I work in hospitals caring for patients?",  # paraphrase: few shared words
    "I want to write code for a living",                 # paraphrase
    "CSE-101",                                           # exact term: keyword search shines
    "what jobs involve numbers and money?",
]

# nomic-embed-text was trained with task prefixes; bge-m3 needs none.
PREFIX = {
    "nomic-embed-text": ("search_query: ", "search_document: "),
    "bge-m3": ("", ""),
}


def embed(model: str, texts: list[str]) -> list[list[float]]:
    body = json.dumps({"model": model, "input": texts}).encode()
    req = urllib.request.Request(OLLAMA, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["embeddings"]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9-]+", text.lower()))


def keyword_score(query: str, doc: str) -> float:
    """Crude keyword baseline: fraction of query words that appear in the doc."""
    q = words(query)
    return len(q & words(doc)) / len(q)


def show(title: str, scored: list[tuple[float, str]], k: int = 3) -> None:
    print(f"  {title}")
    for score, doc in sorted(scored, reverse=True)[:k]:
        print(f"    {score:6.3f}  {doc[:70]}")


def main() -> None:
    for model, (qp, dp) in PREFIX.items():
        doc_vecs = embed(model, [dp + d for d in DOCS])  # "index" step: done once
        print(f"\n=== {model}: {len(doc_vecs)} docs, {len(doc_vecs[0])} numbers per vector")
        print(f"    first 5 numbers of doc 0: {[round(x, 3) for x in doc_vecs[0][:5]]}")
        for query in QUERIES:
            q_vec = embed(model, [qp + query])[0]  # "query" step: per question
            print(f"\nQ: {query}")
            show("vector search (cosine):", [(cosine(q_vec, v), d) for v, d in zip(doc_vecs, DOCS)])
            if model == "bge-m3":  # keyword baseline is model-independent; print once
                continue
            show("keyword overlap:", [(keyword_score(query, d), d) for d in DOCS])


if __name__ == "__main__":
    main()
