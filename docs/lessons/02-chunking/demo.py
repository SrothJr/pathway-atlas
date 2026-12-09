"""Lesson 2 demo: how the text we embed (the "chunk") changes what search finds.

Same records, three ways of turning them into text:
  raw    description only
  cards  title first + other names + type/code + description + relationships (skill <-> jobs)
  big    like cards, but occupation cards list ALL their skills (long chunks)

Runs 10 posting-style questions (synthetic, written for this lesson) with known right answers and reports
where the right answer ranks. Needs: Ollama with bge-m3, and `uv run pathway-atlas fetch esco` done first.
Standard library only. Embeddings are cached in data/cache/lesson02/ (gitignored).

    python3 docs/lessons/02-chunking/demo.py                 # summary table
    python3 docs/lessons/02-chunking/demo.py --show cards    # print example chunks for one strategy
    python3 docs/lessons/02-chunking/demo.py -v              # per-question ranks and top hits
"""

import argparse
import hashlib
import json
import math
import urllib.request
from pathlib import Path

OLLAMA = "http://localhost:11434/api/embed"
MODEL = "bge-m3"
RAW = Path("data/raw/esco")
CACHE = Path("data/cache/lesson02")
KEEP_ISCO = ("251", "252", "351")

# (question, right answers as "kind:title"). Synthetic, written for this lesson.
QUESTIONS = [
    ("What is JavaScript and which jobs use it?", {"skill:JavaScript"}),
    ("The posting asks for experience writing unit tests.", {"skill:perform software unit testing"}),
    ("Which roles need knowledge of cloud platforms?", {"skill:cloud technologies"}),
    ("Job requires Microsoft SQL Server experience.", {"skill:SQL Server"}),
    ("What is DevOps?", {"skill:DevOps"}),
    ("Looking for a Python developer.", {"skill:Python (computer programming)"}),
    ("What does a database administrator do day to day?", {"occupation:database administrator"}),
    ("I want a job protecting company systems from hackers.",
     {"occupation:ICT security administrator", "occupation:ICT security technician",
      "occupation:ICT security consultant", "occupation:ICT security manager", "occupation:chief ICT security officer"}),
    ("Entry-level job helping office staff fix their computer problems.",
     {"occupation:ICT help desk agent", "occupation:ICT technician"}),
    ("Which job builds websites and writes front-end code?", {"occupation:web developer"}),
]


def load():
    occs = [json.loads(p.read_text()) for p in sorted((RAW / "occupations").glob("*.json"))]
    occs = [o for o in occs if o.get("code", "").startswith(KEEP_ISCO)]  # drop ISCO 352 (broadcasting)
    skills = {s["uri"]: s for s in (json.loads(p.read_text()) for p in sorted((RAW / "skills").glob("*.json")))}
    return occs, skills


def alt(rec, n=8):
    return ", ".join((rec.get("alternativeLabel", {}).get("en") or [])[:n])


def desc(rec):
    return " ".join(rec.get("description", {}).get("en", {}).get("literal", "").split())


def build_chunks(strategy, occs, skills):
    """Return a list of (id, text). id is 'kind:title' so we can check answers."""
    # Reverse links: which of OUR occupations need each skill (essential vs optional)
    needed_by = {u: {"essential": [], "optional": []} for u in skills}
    for o in occs:
        for kind, key in (("essential", "hasEssentialSkill"), ("optional", "hasOptionalSkill")):
            for s in o["_links"].get(key, []):
                if s["uri"] in needed_by:
                    needed_by[s["uri"]][kind].append(o["title"])

    chunks = []
    for o in occs:
        ess = [s["title"] for s in o["_links"].get("hasEssentialSkill", [])]
        opt = [s["title"] for s in o["_links"].get("hasOptionalSkill", [])]
        if strategy == "raw":
            text = desc(o)
        else:
            listed = ess if strategy == "cards" else ess + opt
            text = (f"Occupation: {o['title']}\nAlso called: {alt(o)}\nISCO-08 code: {o['code']}\n{desc(o)}\n"
                    f"Essential skills: {', '.join(listed if strategy == 'big' else listed[:15])}")
        chunks.append((f"occupation:{o['title']}", text))

    for uri, s in skills.items():
        if strategy == "raw":
            text = desc(s)
        else:
            stype = (s["_links"].get("hasSkillType") or [{}])[0].get("title", "skill")
            nb = needed_by[uri]
            text = (f"Skill: {s['title']} ({stype})\nAlso called: {alt(s)}\n{desc(s)}\n"
                    f"Essential for: {', '.join(nb['essential'][:8]) or '-'}\n"
                    f"Optional for: {', '.join(nb['optional'][:8]) or '-'}")
        chunks.append((f"skill:{s['title']}", text))
    return chunks


def embed(texts):
    """Embed with Ollama, caching each vector by a hash of (model, text)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    keys = [hashlib.sha256(f"{MODEL}\n{t}".encode()).hexdigest() for t in texts]
    todo = [(k, t) for k, t in zip(keys, texts) if not (CACHE / k).exists()]
    for i in range(0, len(todo), 32):
        batch = todo[i:i + 32]
        req = urllib.request.Request(OLLAMA, json.dumps({"model": MODEL, "input": [t for _, t in batch]}).encode(),
                                     {"Content-Type": "application/json"})
        for (k, _), v in zip(batch, json.load(urllib.request.urlopen(req))["embeddings"]):
            (CACHE / k).write_text(json.dumps(v))
        print(f"  embedded {min(i + 32, len(todo))}/{len(todo)} new chunks", end="\r")
    if todo:
        print()
    return [json.loads((CACHE / k).read_text()) for k in keys]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", choices=["raw", "cards", "big"], help="print example chunks and exit")
    ap.add_argument("-v", "--verbose", action="store_true", help="per-question ranks and top-3 hits")
    args = ap.parse_args()

    occs, skills = load()
    if args.show:
        chunks = dict(build_chunks(args.show, occs, skills))
        for cid in ["occupation:web developer", "skill:JavaScript", "skill:Haskell"]:
            print(f"--- {cid} ({len(chunks[cid].split())} words)\n{chunks[cid]}\n")
        return

    print(f"{len(occs)} occupations + {len(skills)} skills, model {MODEL}")
    q_vecs = embed([q for q, _ in QUESTIONS])
    results = {}
    for strategy in ["raw", "cards", "big"]:
        chunks = build_chunks(strategy, occs, skills)
        vecs = embed([t for _, t in chunks])
        ranks = []
        for (q, answers), qv in zip(QUESTIONS, q_vecs):
            order = sorted(range(len(chunks)), key=lambda i: cosine(qv, vecs[i]), reverse=True)
            rank = next(r for r, i in enumerate(order, 1) if chunks[i][0] in answers)
            ranks.append(rank)
            if args.verbose:
                top = ", ".join(chunks[i][0] for i in order[:3])
                print(f"  [{strategy:5}] rank {rank:>3}  {q}\n           top3: {top}")
        avg_words = sum(len(t.split()) for _, t in chunks) / len(chunks)
        results[strategy] = (ranks, avg_words)

    print(f"\n{'strategy':8} {'hit@1':>6} {'hit@5':>6} {'MRR':>6} {'avg words':>10}   ranks per question")
    for strategy, (ranks, avg_words) in results.items():
        hit1 = sum(r == 1 for r in ranks) / len(ranks)
        hit5 = sum(r <= 5 for r in ranks) / len(ranks)
        mrr = sum(1 / r for r in ranks) / len(ranks)
        print(f"{strategy:8} {hit1:6.0%} {hit5:6.0%} {mrr:6.2f} {avg_words:10.0f}   {ranks}")


if __name__ == "__main__":
    main()
