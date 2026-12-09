"""Pathway Atlas command line. Usage: uv run pathway-atlas fetch {onet,esco}"""

import argparse
from pathlib import Path

RAW_DIR = Path("data/raw")  # gitignored: third-party data is never committed


def main() -> None:
    parser = argparse.ArgumentParser(prog="pathway-atlas")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="download a source into data/raw/ (gitignored)")
    fetch.add_argument("source", choices=["onet", "esco"])
    args = parser.parse_args()

    if args.command == "fetch":
        if args.source == "onet":
            from pathway_atlas.sources import onet as mod
        else:
            from pathway_atlas.sources import esco as mod
        result = mod.fetch(RAW_DIR)
        print("\nRecord in data/sources.yaml:")
        for k, v in result.items():
            print(f"  {k}: {v}")
