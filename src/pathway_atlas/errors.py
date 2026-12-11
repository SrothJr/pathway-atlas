"""Turn known failures into one line that says what is wrong and how to fix it (Lesson 22).

Only failures we understand are translated (a service is down, a model is not pulled, a build step was skipped).
Anything else is a bug: `explain` returns None and the CLI shows the full traceback, as before.
PATHWAY_ATLAS_DEBUG=1 always shows the traceback.
"""

import json
from pathlib import Path

import httpx

from pathway_atlas.config import ollama_url, qdrant_url

# Missing file -> the command that creates it. Paths are relative to the repo folder.
BUILDS = [
    ("data/raw/onet", "uv run pathway-atlas fetch onet"),
    ("data/raw/esco", "uv run pathway-atlas fetch esco"),
    ("data/processed/cards.jsonl", "uv run pathway-atlas build-cards"),
    ("data/processed/graph.sqlite", "uv run pathway-atlas build-graph"),
]
DOCTOR = "Run `uv run pathway-atlas doctor` to check everything."


def leaves(exc: BaseException):
    """The real errors inside an exception group (async code such as the MCP client wraps them), then each error's
    cause chain (a library error often wraps the network error that started it)."""
    if isinstance(exc, BaseExceptionGroup):
        for e in exc.exceptions:
            yield from leaves(e)
        return
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        yield exc
        exc = exc.__cause__ or exc.__context__


def explain(exc: BaseException) -> str | None:
    for e in leaves(exc):
        msg = _one(e)
        if msg:
            return msg
    return None


def _one(e: BaseException) -> str | None:
    mod = type(e).__module__
    if mod.startswith("qdrant_client"):
        text = str(e)
        if "doesn't exist" in text or "Not found" in text:
            return "Qdrant has no search index yet. Fix: uv run pathway-atlas index"
        return (f"Qdrant is not reachable at {qdrant_url()} ({_short(text)}). Fix: docker compose up -d "
                f"(in the repo folder), or set QDRANT_URL if it runs elsewhere.")
    if isinstance(e, httpx.HTTPStatusError) and _is_ollama(e):
        body = _ollama_error(e.response)
        model = _model_of(e.request)
        if e.response.status_code == 404 and model:
            return f"Ollama has no model '{model}' ({body}). Fix: ollama pull {model}"
        return f"Ollama returned {e.response.status_code}: {body or e}"
    if isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout)) and _is_ollama(e):
        return (f"Ollama is not reachable at {ollama_url()}. Fix: start Ollama (the app, or `ollama serve`); check "
                f"with `curl {ollama_url('/api/tags')}`. Set OLLAMA_HOST if it runs elsewhere.")
    if isinstance(e, FileNotFoundError) and e.filename:
        name = Path(e.filename).as_posix()
        for prefix, fix in BUILDS:
            if name.startswith(prefix):
                hint = "" if Path("pyproject.toml").exists() else " (Also: run commands from the repo folder.)"
                return f"{name} is missing. Fix: {fix}{hint}"
    if type(e).__name__ == "GraphError":  # written for humans already (graph.py)
        return f"prerequisite graph: {e}"
    return None


def _is_ollama(e: httpx.HTTPError) -> bool:
    try:  # httpx raises if no request is attached
        return str(e.request.url).startswith(ollama_url())
    except Exception:  # noqa: BLE001 - no request attached
        return False


def _model_of(request) -> str | None:
    try:
        return json.loads(request.content).get("model")
    except Exception:  # noqa: BLE001 - best effort: only improves an error message
        return None


def _ollama_error(response) -> str:
    try:
        return response.json().get("error", "")
    except Exception:  # noqa: BLE001 - best effort: only improves an error message
        return ""


def _short(text: str) -> str:
    return text.strip().splitlines()[-1][:120] if text.strip() else "no answer"
