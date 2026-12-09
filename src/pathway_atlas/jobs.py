"""Job posting analysis without an LLM (Lesson 10): whole-posting search plus a per-requirement breakdown.

Ranking = whole-posting hybrid search (skills/tools) and the occupation kind filter: the proven Phase 2 pipeline.
Splitting into requirements was measured as a *ranking* method in Lesson 10 and did not beat whole-posting
search (dev: noise-level gain; held-out v1: worse). So the split is extra structure, not a re-ranking: each
requirement gets its own matches (what a gap analysis needs), and non-skill lines are reported as set_aside.

Split steps: lines, bullets, sentences, commas, semicolons, colons, brackets -> strip lead-ins ("must know",
"experience with") -> set aside non-skill pieces (degree, years, logistics) -> first piece that looks like a job
title becomes the title. Rule-based and deliberately simple; set_aside makes sure nothing disappears silently.
"""

import re

from pathway_atlas.embed import embed
from pathway_atlas.store import search_embedded

MODEL = "bge-m3"

# Split points: newlines, bullets, sentence ends ('.' followed by space/end, so Node.js and .NET survive),
# Bangla danda, ; , : and brackets. Not "and"/"/": "hardware and software troubleshooting" and "CI/CD" stay whole.
SPLIT = re.compile(r"\n|^\s*(?:[-*•▪●]|\d+[.)])\s+|\.(?=\s|$)|[।;,:()\[\]]", re.M)

LEAD_INS = re.compile(
    r"^(?:(?:we are )?hiring|wanted|looking for|required|requirements?|responsibilities|skills?|"
    r"must (?:have|know)|should (?:have|know)|good|strong|solid|excellent|hands-on|basic|working|"
    r"(?:experience|knowledge|familiarity|proficiency|expertise|skilled) (?:with|in|of)|proficient (?:with|in)|"
    r"ability to|able to)\b[\s:-]*",
    re.I,
)
TRAILERS = re.compile(r"\s*\b(?:is a plus|preferred|required|is required|wanted|a must|mandatory)\s*$", re.I)

# Pieces that are about the candidate or the job ad, not a skill to learn. Shown back as set_aside.
NON_SKILL = re.compile(
    r"\b(?:b\.?\s?sc|m\.?\s?sc|bachelor|master'?s?|degree|diploma|cgpa|hsc|ssc|graduate|"
    r"\d+\+?\s*(?:years?|yrs?)|fresh(?:er|ers)?|may apply|apply|salary|negotiable|location|deadline|"
    r"age\b|full[- ]time|part[- ]time|remote|on-?site|office|benefits?|bonus|joining)\b",
    re.I,
)
JOB_WORDS = re.compile(
    r"\b(?:engineer|developer|programmer|analyst|officer|administrator|admin|manager|specialist|technician|"
    r"designer|architect|intern|executive|tester|consultant|scientist|lead|support)s?\b",
    re.I,
)
SECTION_HEADERS = {"requirements", "requirement", "responsibilities", "skills", "job requirements",
                   "qualifications", "job description", "about the role", "what you will do"}


def _clean(piece: str) -> str:
    piece = piece.strip(" \t-–—*•")
    for _ in range(2):  # "Must have strong ..." needs two passes
        piece = LEAD_INS.sub("", piece).strip()
    return TRAILERS.sub("", piece).strip(" .-")


def split_posting(text: str) -> dict:
    """-> {"title": str | None, "requirements": [str], "set_aside": [str]}"""
    title, reqs, aside, seen = None, [], [], set()
    for raw in SPLIT.split(text):
        if not raw or not raw.strip():
            continue
        raw = raw.strip()
        piece = _clean(raw)
        if len(piece) < 2 or piece.lower() in SECTION_HEADERS:
            continue
        if NON_SKILL.search(piece):
            aside.append(raw)
            continue
        if title is None and not reqs and JOB_WORDS.search(piece) and len(piece.split()) <= 6:
            title = piece
            continue
        key = piece.lower()
        if key not in seen:
            seen.add(key)
            reqs.append(piece)
    return {"title": title, "requirements": reqs, "set_aside": aside}


MAX_REQUIREMENTS = 30  # bounds the work for very long pastes; the rest is reported, not searched


def analyze_posting(text: str, limit: int = 10, per_requirement: int = 3, occupations: int = 3) -> dict:
    """-> {title, occupations, matches (whole posting), requirements [{requirement, matches}], set_aside, skipped}"""
    parts = split_posting(text)
    reqs, skipped = parts["requirements"][:MAX_REQUIREMENTS], parts["requirements"][MAX_REQUIREMENTS:]
    vecs = embed([text] + reqs, MODEL, "query")  # one batched call to Ollama
    return {
        "title": parts["title"],
        "occupations": search_embedded(text, vecs[0], MODEL, "hybrid", occupations, ["occupation"]),
        "matches": search_embedded(text, vecs[0], MODEL, "hybrid", limit, ["skill", "tool"]),
        "requirements": [{"requirement": q, "matches": search_embedded(q, v, MODEL, "hybrid", per_requirement,
                                                                         ["skill", "tool"])}
                         for q, v in zip(reqs, vecs[1:])],
        "set_aside": parts["set_aside"],
        "skipped": skipped,
    }
