"""Lesson 21: are ESCO cards independent of the order the API returns links in?

uv run python docs/lessons/21-reproducible-cards/try_shuffle.py
Copies data/raw/esco into a temp dir 3 times (original order + 2 shuffles of every `_links` list, which is what
the ESCO API does between calls), builds cards from each, and compares. Exit code 1 if any card differs.
Needs `uv run pathway-atlas fetch esco` first. Writes nothing in the repo.
"""

import json
import random
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from pathway_atlas.ingest.cards import esco_cards

RAW = Path("data/raw/esco")


def copy_shuffled(dst: Path, seed: int | None) -> None:
    rng = random.Random(seed)
    for src in RAW.rglob("*.json"):
        rec = json.loads(src.read_text())
        if seed is not None:
            for links in rec.get("_links", {}).values():
                if isinstance(links, list):
                    rng.shuffle(links)
        out = dst / "esco" / src.relative_to(RAW)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec))


def build(seed: int | None) -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as d:
        copy_shuffled(Path(d), seed)
        return {c.id: asdict(c) for c in esco_cards(Path(d))}


runs = {name: build(seed) for name, seed in (("original", None), ("shuffle 1", 1), ("shuffle 2", 2))}
base = runs["original"]
bad = 0
for name, cards in list(runs.items())[1:]:
    diff = [i for i in base if cards.get(i) != base[i]]
    bad += len(diff)
    print(f"{name}: {len(cards)} cards, {len(diff)} differ from original order" + (f" (e.g. {diff[0]})" if diff else ""))
sys.exit(1 if bad else 0)
