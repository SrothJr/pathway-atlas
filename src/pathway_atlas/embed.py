"""Embeddings via the host Ollama, with an on-disk cache.

Some models are trained with task prefixes and score worse without them. nomic-embed-text expects
"search_query: " on questions and "search_document: " on the texts being searched; bge-m3 uses no prefix.
"""

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import httpx

from pathway_atlas.config import ollama_url

CACHE_DIR = Path("data/cache/embed")  # gitignored

# name -> (ollama model, query prefix, document prefix)
MODELS = {
    "bge-m3": ("bge-m3", "", ""),
    "nomic-embed-text": ("nomic-embed-text", "search_query: ", "search_document: "),
    # Same model without prefixes, kept only to show what the prefixes are worth.
    "nomic-embed-text:noprefix": ("nomic-embed-text", "", ""),
}


def embed(texts: list[str], model: str, role: str, batch: int = 32) -> list[list[float]]:
    """Embed texts as role 'query' or 'document'. Vectors are cached per (ollama model, exact input text)."""
    ollama_model, q_prefix, d_prefix = MODELS[model]
    inputs = [(q_prefix if role == "query" else d_prefix) + t for t in texts]
    cache = CACHE_DIR / ollama_model.replace(":", "_")
    cache.mkdir(parents=True, exist_ok=True)
    keys = [hashlib.sha256(t.encode()).hexdigest() for t in inputs]

    todo = [(k, t) for k, t in zip(keys, inputs) if not (cache / k).exists()]
    with httpx.Client(timeout=300) as client:
        for i in range(0, len(todo), batch):
            chunk = todo[i : i + batch]
            for attempt in range(3):  # Ollama may briefly return 500 while it swaps models in GPU memory
                r = client.post(ollama_url("/api/embed"), json={"model": ollama_model, "input": [t for _, t in chunk]})
                if r.status_code < 500:
                    break
                time.sleep(2 * (attempt + 1))
            r.raise_for_status()
            for (k, _), vec in zip(chunk, r.json()["embeddings"]):
                tmp = cache / f".{k}.{os.getpid()}.{id(chunk)}.tmp"  # atomic: parallel readers (HTTP server)
                tmp.write_text(json.dumps(vec))                       # never see a half-written file
                os.replace(tmp, cache / k)
            if sys.stderr.isatty():  # progress for a person at a terminal; servers (stdio/HTTP) stay quiet
                print(f"  {model}: embedded {min(i + batch, len(todo))}/{len(todo)} new texts", end="\r", flush=True,
                      file=sys.stderr)  # stderr: stdout is the protocol channel when run inside the MCP server
    if todo and sys.stderr.isatty():
        print(file=sys.stderr)
    return [json.loads((cache / k).read_text()) for k in keys]
