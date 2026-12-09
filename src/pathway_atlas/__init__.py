"""Pathway Atlas command line. Usage: uv run pathway-atlas fetch {onet,esco}"""

import argparse
from pathlib import Path

RAW_DIR = Path("data/raw")  # gitignored: third-party data is never committed


def main() -> None:
    parser = argparse.ArgumentParser(prog="pathway-atlas")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="download a source into data/raw/ (gitignored)")
    fetch.add_argument("source", choices=["onet", "esco"])
    sub.add_parser("build-cards", help="turn data/raw/ into data/processed/cards.jsonl (gitignored)")
    ev = sub.add_parser("eval-retrieval", help="score dense retrieval against a gold set")
    ev.add_argument("-m", "--model", action="append", help="embedding model (repeatable); default: all known")
    ev.add_argument("--gold", type=Path, default=Path("eval/gold_v0.yaml"))
    ev.add_argument("-v", "--verbose", action="store_true", help="per-question ranks")
    args = parser.parse_args()

    if args.command == "eval-retrieval":
        from pathway_atlas.embed import MODELS
        from pathway_atlas.eval.retrieval import run

        run(args.model or list(MODELS), Path("data/processed/cards.jsonl"), args.gold, args.verbose)
        return

    if args.command == "build-cards":
        from pathway_atlas.ingest.cards import build

        for k, v in build(RAW_DIR, Path("data/processed/cards.jsonl")).items():
            print(f"  {k}: {v}")
        return

    if args.command == "fetch":
        if args.source == "onet":
            from pathway_atlas.sources import onet as mod
        else:
            from pathway_atlas.sources import esco as mod
        result = mod.fetch(RAW_DIR)
        print("\nRecord in data/sources.yaml:")
        for k, v in result.items():
            print(f"  {k}: {v}")
