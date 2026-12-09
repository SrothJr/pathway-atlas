"""Rerank search hits with qwen3-reranker-0.6b in Ollama (a cross-encoder: reads question + card together).

Score = P("yes") / (P("yes") + P("no")) for the next token, read from Ollama logprobs. Prompt format follows the
official Qwen3-Reranker recipe; model build: tools/reranker/README.md. One model call per card, so only the top N
hits of hybrid search are reranked. Optional and off by default in MCP tools (see DECISIONS.md).
"""

import math
from concurrent.futures import ThreadPoolExecutor

import httpx

from pathway_atlas.config import ollama_url

MODEL = "qwen3-reranker-0.6b"
PREFIX = ('<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct '
          'provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n')
SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"

INSTRUCTS = {
    "generic": "Given a career question, judge whether the passage helps answer it",
    "strict": ("Given a job posting or career question, judge whether the Document is what the Query asks for: "
               "an occupation if it asks about a job, a skill or tool if it asks about a requirement"),
}
DEFAULT_INSTRUCT = "strict"  # better than "generic" in every Lesson 6 setting
WORKERS = 4  # parallel requests; Ollama queues what it can't run at once


def score_one(client: httpx.Client, query: str, doc: str, instruct: str) -> float:
    prompt = f"{PREFIX}<Instruct>: {instruct}\n<Query>: {query}\n<Document>: {doc}{SUFFIX}"
    r = client.post(ollama_url("/api/generate"), json={
        "model": MODEL, "prompt": prompt, "raw": True, "stream": False, "logprobs": True, "top_logprobs": 20,
        "options": {"num_predict": 1, "temperature": 0}})
    r.raise_for_status()
    top = r.json()["logprobs"][0]["top_logprobs"]
    p = {t["token"]: math.exp(t["logprob"]) for t in top}  # exact tokens "yes"/"no", as in the official recipe
    yes, no = p.get("yes", 0.0), p.get("no", 0.0)
    return yes / (yes + no) if yes + no else 0.0


def rerank(query: str, hits: list[dict], top_n: int = 20, instruct: str = DEFAULT_INSTRUCT) -> list[dict]:
    """Re-order the first top_n hits by reranker score (added as "rerank_score"); hits after top_n keep their order."""
    head, tail = hits[:top_n], hits[top_n:]
    text = INSTRUCTS.get(instruct, instruct)  # a key from INSTRUCTS, or a custom instruction string
    with httpx.Client(timeout=120) as client, ThreadPoolExecutor(WORKERS) as pool:
        scores = list(pool.map(lambda h: score_one(client, query, h["text"], text), head))
    head = [{**h, "rerank_score": s} for h, s in zip(head, scores)]
    head.sort(key=lambda h: h["rerank_score"], reverse=True)
    return head + tail
