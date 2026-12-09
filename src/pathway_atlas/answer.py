"""Cited answers: retrieve cards, let a local LLM answer from them with [n] citations, then check the citations.

Retrieval mixes kinds on purpose: requirement cards (skills + tools) AND occupation cards, each searched with a
kind filter, because a posting question needs both "what to learn" and "which jobs fit" (Lesson 4/6 finding).

The citation check is mechanical: every [n] must point at a source we gave the model. It cannot prove a claim
matches its source (that is faithfulness, Phase 6); it does catch made-up source numbers and uncited sentences.
"""

import re
import time

import httpx

from pathway_atlas.config import ollama_url
from pathway_atlas.embed import embed
from pathway_atlas.store import search_embedded

DEFAULT_MODEL = "qwen3.6:35b"  # chosen in Lesson 7 (see DECISIONS.md)
NOT_COVERED = "not covered by the sources"

SYSTEM = f"""You are a career guide for ICT jobs. Answer using ONLY the numbered sources.
Rules:
- After every claim, put the number of the source that supports it in square brackets, like [2] or [1][4].
- Do not add facts, tools or advice that are not in the sources. If the question needs something the sources
  do not contain, write one sentence saying it is "{NOT_COVERED}".
- If the question is a job posting, say which listed skills/tools to learn and which occupations fit.
- Answer in the language of the question (Bangla question -> Bangla answer). Keep skill, tool and job names
  as they appear in the sources.
- Be brief: at most 6 sentences. Plain text, no headings."""


def retrieve(question: str, n_req: int = 6, n_occ: int = 3, rerank_n: int = 0, model: str = "bge-m3") -> list[dict]:
    """Top requirement cards (skills + tools) followed by top occupation cards, hybrid search with kind filters."""
    vec = embed([question], model, "query")[0]
    req = search_embedded(question, vec, model, "hybrid", max(n_req, rerank_n), ["skill", "tool"])
    occ = search_embedded(question, vec, model, "hybrid", max(n_occ, rerank_n), ["occupation"])
    if rerank_n:  # optional toggle, off by default (Lesson 6)
        from pathway_atlas.rerank import rerank

        req, occ = rerank(question, req, rerank_n), rerank(question, occ, rerank_n)
    return req[:n_req] + occ[:n_occ]


def build_prompt(question: str, sources: list[dict]) -> str:
    blocks = "\n\n".join(f"[{i}] {s['text']}" for i, s in enumerate(sources, 1))
    return f"Sources:\n{blocks}\n\nQuestion: {question}"


def check_citations(text: str, n_sources: int) -> dict:
    """Which source numbers were cited, which are invalid, and which sentences carry no citation."""
    cited = [int(n) for group in re.findall(r"\[([\d,\s]+)\]", text) for n in re.findall(r"\d+", group)]
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if len(s.split()) > 3]
    uncited = [s for s in sentences if not re.search(r"\[\d", s) and NOT_COVERED not in s.lower()]
    return {"cited": sorted(set(cited)), "invalid": sorted({n for n in cited if not 1 <= n <= n_sources}),
            "sentences": len(sentences), "uncited_sentences": uncited}


def answer(question: str, llm: str = DEFAULT_MODEL, rerank_n: int = 0) -> dict:
    t0 = time.perf_counter()
    sources = retrieve(question, rerank_n=rerank_n)
    t1 = time.perf_counter()
    r = httpx.post(ollama_url("/api/chat"), timeout=600, json={
        "model": llm, "stream": False, "think": False, "options": {"temperature": 0},
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": build_prompt(question, sources)}]})
    r.raise_for_status()
    text = r.json()["message"]["content"].strip()
    check = check_citations(text, len(sources))
    used = [{"n": n, **{k: sources[n - 1][k] for k in ("id", "kind", "title", "url", "source_id", "license",
                                                       "attribution")}}
            for n in check["cited"] if n not in check["invalid"]]
    return {"question": question, "answer": text, "sources": sources, "used": used, "check": check,
            "model": llm, "retrieve_s": round(t1 - t0, 2), "generate_s": round(time.perf_counter() - t1, 2)}


def format_answer(res: dict) -> str:
    """Answer text + numbered reference list + attribution lines (required by the source licenses)."""
    lines = [res["answer"], "", "Sources:"]
    lines += [f"  [{u['n']}] {u['title']} ({u['kind']}, {u['source_id']}) {u['url']}" for u in res["used"]]
    lines += ["", *sorted({u["attribution"] for u in res["used"]})]
    c = res["check"]
    if c["invalid"]:
        lines.append(f"WARNING: invalid citation numbers {c['invalid']}")
    if c["uncited_sentences"]:
        lines.append(f"NOTE: {len(c['uncited_sentences'])} sentence(s) without a citation")
    lines.append(f"({res['model']}, retrieve {res['retrieve_s']}s, generate {res['generate_s']}s)")
    return "\n".join(lines)
