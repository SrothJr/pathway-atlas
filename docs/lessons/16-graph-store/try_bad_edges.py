"""Lesson 16: feed the graph builder broken edge files and check each is rejected.

Run from the repo root: uv run python docs/lessons/16-graph-store/try_bad_edges.py
Writes only to a temporary directory; the real data/processed/graph.sqlite is not touched.
"""

import tempfile
from pathlib import Path

import yaml

from pathway_atlas.graph import ESCO_REVIEW, HAND_WRITTEN, GraphError, build

CARDS, RAW = Path("data/processed/cards.jsonl"), Path("data/raw")
good_hand = yaml.safe_load(HAND_WRITTEN.read_text())
good_esco = yaml.safe_load(ESCO_REVIEW.read_text())
PY, DJANGO, SQL = "onet:tool:python", "onet:tool:django", "onet:tool:structured-query-language-sql"


def case(name, hand=None, esco=None):
    with tempfile.TemporaryDirectory() as d:
        h, e, out = Path(d, "h.yaml"), Path(d, "e.yaml"), Path(d, "g.sqlite")
        h.write_text(yaml.safe_dump(hand or good_hand))
        e.write_text(yaml.safe_dump(esco or good_esco))
        try:
            build(CARDS, RAW, out, h, e)
            print(f"ACCEPTED  {name}")
        except GraphError as err:
            print(f"rejected  {name}: {err}  (graph file written: {out.exists()})")


def with_edges(*extra):
    return {**good_hand, "edges": good_hand["edges"] + list(extra)}


case("the real files")
case("cycle Django -> Python", hand=with_edges({"before": DJANGO, "after": PY, "confidence": "high", "reason": "x"}))
case("unknown card id", hand=with_edges({"before": "onet:tool:laravel", "after": PY, "confidence": "high",
                                         "reason": "x"}))
case("duplicate edge", hand=with_edges({"before": PY, "after": DJANGO, "confidence": "medium", "reason": "x"}))
case("self-loop", hand=with_edges({"before": SQL, "after": SQL, "confidence": "high", "reason": "x"}))
case("missing reason", hand=with_edges({"before": SQL, "after": PY, "confidence": "high", "reason": ""}))
case("occupation as prerequisite", hand=with_edges({"before": "onet:occupation:15-1252.00", "after": PY,
                                                    "confidence": "high", "reason": "x"}))
# ESCO pair #20/#42 point at each other. Keeping both must fail.
esco = yaml.safe_load(ESCO_REVIEW.read_text())
for e in esco["edges"]:
    if e["n"] in (20, 42):
        e.update(decision="keep", kind="learn_first")
case("keep ESCO #20 and #42 (2-cycle)", esco=esco)
