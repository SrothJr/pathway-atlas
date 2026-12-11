"""Lesson 3 side check: do Bangla questions find the right English cards? Run: uv run python docs/lessons/03-gold-set/bangla_check.py"""
# Throwaway: do Bangla questions find the right English cards? (synthetic questions)
from pathlib import Path

from pathway_atlas.embed import embed
from pathway_atlas.eval.retrieval import _normalize, load_cards, rank_cards

cards = load_cards(Path("data/processed/cards.jsonl"))
qs = [("পাইথন প্রোগ্রামিং জানতে হবে", "Python"),          # must know Python programming
      ("ডাটাবেস অ্যাডমিনিস্ট্রেটর কী কাজ করে?", "database administrator"),  # what does a DBA do
      ("কম্পিউটার নেটওয়ার্ক রক্ষণাবেক্ষণের চাকরি", "network"),  # job maintaining computer networks
      ("সফটওয়্যার টেস্টিং এর কাজ", "test")]                    # software testing work
for m in ["bge-m3", "nomic-embed-text"]:
    D = [_normalize(v) for v in embed([c["text"] for c in cards], m, "document")]
    Q = [_normalize(v) for v in embed([q for q, _ in qs], m, "query")]
    print(m)
    for (q, want), qv in zip(qs, Q):
        top = [cards[i]["title"] for i in rank_cards(qv, D)[:3]]
        print(f"  want~'{want}': {top}")
