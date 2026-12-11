"""Job posting analysis without an LLM (Lesson 10): whole-posting search plus a per-requirement breakdown.

Ranking = whole-posting hybrid search (skills/tools) and the occupation kind filter: the proven Phase 2 pipeline.
Splitting into requirements was measured as a *ranking* method in Lesson 10 and did not beat whole-posting
search (dev: noise-level gain; held-out v1: worse). So the split is extra structure, not a re-ranking: each
requirement gets its own matches (what a gap analysis needs), and non-skill lines are reported as set_aside.

Split steps: units (lines, bullets, sentences) -> pieces (commas, colons, brackets) -> drop section headers ->
strip lead-ins ("must know", "experience with") -> set aside non-skill pieces (degree, years, logistics; sticky
within a unit) -> first piece that looks like a job title becomes the title. Rule-based and deliberately simple;
set_aside makes sure nothing disappears silently. Rules were fixed from dev misses only (Lessons 10-11).
"""

import re

from pathway_atlas.embed import embed
from pathway_atlas.prep import _names, _words, link_confidence
from pathway_atlas.store import search_embedded

MODEL = "bge-m3"

# Two split levels. Level 1 = units: newlines, bullets (-, *, •, 1., 1), ১.), sentence ends ('.' + space +
# capital/Bangla letter, so "B.Sc. in CSE", Node.js and .NET survive), Bangla danda, ';'.
# Level 2 = pieces inside a unit: ',' (not "60,000"), ':' and brackets. Never "and" or "/": "hardware and software
# troubleshooting" and "CI/CD" stay whole.
UNITS = re.compile(r"\n|^\s*(?:[-*•▪●]|\d+[.)])\s+|\.(?=\s+[A-Zঀ-৿]|\s*$)|[।;]", re.MULTILINE)
PIECES = re.compile(r",(?!\d)|[:()\[\]]")

LEAD_INS = re.compile(
    r"^(?:(?:we are )?hiring|wanted|looking for|required|requirements?|responsibilities|skills?|"
    r"must (?:have|know)|should (?:have|know)|good|strong|solid|excellent|hands-on|basic|working|"
    r"(?:experience|knowledge|familiarity|proficiency|expertise|skilled) (?:with|in|of)|proficient (?:with|in)|"
    r"ability to|able to|and|or)\b[\s:-]*",
    re.IGNORECASE,
)
TRAILERS = re.compile(r"\s*\b(?:is a plus|preferred|required|is required|wanted|(?:is )?a must|mandatory|"
                      r"(?:is an|will be an) (?:added )?advantage)\s*$", re.IGNORECASE)

# About the candidate or the job ad, not a skill to learn. Shown back as set_aside. Inside a unit, everything
# after a set-aside piece is set aside too ("Graduate in CSE, Statistics or a related subject").
# Bangla: স্নাতক graduate, বছর year, অভিজ্ঞতা experience, বেতন salary, আলোচনা সাপেক্ষে negotiable,
# প্রতিষ্ঠান organisation. (No \b around Bangla: vowel signs are not word characters for Python's re.)
NON_SKILL = re.compile(
    r"\b(?:b\.?\s?sc|m\.?\s?sc|bachelor|master'?s?|degree|diploma|cgpa|hsc|ssc|graduate|"
    r"\d+\+?\s*(?:years?|yrs?)|fresh(?:er|ers)?|may apply|apply|salary|negotiable|location|deadline|"
    r"age\b|full[- ]time|part[- ]time|remote|on-?site|benefits?|bonus|joining|working hours|"
    r"(?:mid|entry|senior|junior)[- ]level)\b|স্নাতক|বছর|অভিজ্ঞতা|বেতন|আলোচনা সাপেক্ষে|প্রতিষ্ঠান",
    re.IGNORECASE,
)
JOB_WORDS = re.compile(
    r"\b(?:engineer|developer|programmer|analyst|officer|administrator|admin|manager|specialist|technician|"
    r"designer|architect|intern|executive|tester|consultant|scientist|lead|support)s?\b",
    re.IGNORECASE,
)
# Section headers: dropped, not searched, not set aside.
HEADER = re.compile(
    r"^(?:(?:job|key|additional|educational|experience) )?(?:responsibilities|requirements?|qualifications?|"
    r"description|context)$|^(?:skills|about the role|what you will do|what we are looking for|we offer|"
    r"employment status)$|^(?:দায়িত্বসমূহ|যোগ্যতা|পদের নাম)$",
    re.IGNORECASE,
)


def _clean(piece: str) -> str:
    piece = piece.strip(" \t-–—*•")
    for _ in range(2):  # "Must have strong ..." needs two passes
        piece = LEAD_INS.sub("", piece).strip()
    return TRAILERS.sub("", piece).rstrip(" .-").lstrip(" -")  # keep a leading '.' (.NET)


def split_posting(text: str) -> dict:
    """-> {"title": str | None, "requirements": [str], "set_aside": [str]}"""
    title, reqs, aside, seen = None, [], [], set()
    for unit in UNITS.split(text):
        if not unit or not unit.strip():
            continue
        sticky = False  # set once a piece of this unit is set aside
        for raw in PIECES.split(unit):
            raw = (raw or "").strip()
            piece = _clean(raw)
            if len(piece) < 2 or HEADER.match(piece):
                continue
            if sticky or NON_SKILL.search(raw) or NON_SKILL.search(piece):
                sticky = True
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


def pick(requirement: str, matches: list[dict]) -> list[str]:
    """Rule-based (no LLM) choice of the skills a requirement line names. Search returns something near even for
    lines the map does not cover ("CCNA certification" -> Nexpose), so the top match alone is not trusted:
    1. a match the line names exactly ("SQL" -> Structured query language SQL, not SQL Server): that one;
    2. else every match whose name appears in the line ("Python and Django" -> Python, Django);
    3. else a match whose names contain the whole line; else nothing (no confident match)."""
    conf = [(m, link_confidence(requirement, m)) for m in matches]
    exact = [m for m, c in conf if c == "exact"]
    if exact:
        return [exact[0]["title"]]
    words = _words(requirement)
    named = [m["title"] for m in matches if any(_words(n) and _words(n) <= words for n in _names(m))]
    if named:
        return list(dict.fromkeys(named))
    return [m["title"] for m, c in conf if c == "contains"][:1]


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

