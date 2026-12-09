"""`pathway-atlas doctor`: check services, models and built files, and say how to fix what is missing (Lesson 22).

Read-only and quick (short timeouts). Exit code 1 if something required is missing.
"""

from pathlib import Path

import httpx

from pathway_atlas.config import ollama_url, qdrant_url

CARDS = Path("data/processed/cards.jsonl")
GRAPH = Path("data/processed/graph.sqlite")


def _check(ok: bool, what: str, fix: str = "", required: bool = True) -> bool:
    mark = "ok  " if ok else ("FAIL" if required else "warn")
    print(f"  {mark} {what}" + ("" if ok or not fix else f"\n       fix: {fix}"))
    return ok or not required


def run(embed_model: str, agent_model: str) -> int:
    from pathway_atlas.store import collection_name

    good = True
    print("Folder")
    good &= _check(Path("pyproject.toml").exists() and "pathway-atlas" in Path("pyproject.toml").read_text(),
                   f"in the repo folder ({Path.cwd()})", "cd into the pathway-atlas folder (data paths are relative)")

    print(f"Ollama ({ollama_url()})")
    try:
        names = {m["name"] for m in httpx.get(ollama_url("/api/tags"), timeout=3).json()["models"]}
        have = names | {n.removesuffix(":latest") for n in names}
        _check(True, "reachable")
        good &= _check(embed_model in have, f"embedding model {embed_model} (needed for search)",
                       f"ollama pull {embed_model}")
        good &= _check(agent_model in have, f"agent model {agent_model} (needed for `agent`, not for the MCP tools)",
                       f"ollama pull {agent_model}, or pass another tool-calling model with --llm", required=False)
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        good &= _check(False, f"reachable ({type(exc).__name__})",
                       "start Ollama (the app, or `ollama serve`); set OLLAMA_HOST if it runs elsewhere")

    print("Data files")
    for path, fix in (("data/raw/onet", "uv run pathway-atlas fetch onet"),
                      ("data/raw/esco", "uv run pathway-atlas fetch esco")):
        good &= _check(Path(path).is_dir() and any(Path(path).iterdir()), path, fix)
    n_cards = sum(1 for _ in CARDS.open()) if CARDS.exists() else 0
    good &= _check(n_cards > 0, f"{CARDS} ({n_cards} cards)", "uv run pathway-atlas build-cards")
    good &= _check(GRAPH.exists(), str(GRAPH), "uv run pathway-atlas build-graph")

    print(f"Qdrant ({qdrant_url()})")
    try:
        r = httpx.get(f"{qdrant_url()}/collections/{collection_name(embed_model)}", timeout=3)
        _check(True, "reachable")
        points = r.json()["result"]["points_count"] if r.status_code == 200 else 0
        good &= _check(r.status_code == 200, f"search index {collection_name(embed_model)} ({points} points)",
                       "uv run pathway-atlas index")
        if r.status_code == 200 and n_cards:
            good &= _check(points == n_cards, "index matches cards.jsonl",
                           "uv run pathway-atlas index (cards were rebuilt since the last index)")
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        good &= _check(False, f"reachable ({type(exc).__name__})",
                       "docker compose up -d (in the repo folder); set QDRANT_URL if it runs elsewhere")

    print("All required checks passed." if good else "Some required checks failed (see fix lines).")
    return 0 if good else 1
