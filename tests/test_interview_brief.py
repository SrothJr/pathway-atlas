"""Interview fact block: short `brief` by default, full `render_facts` with --details. No model, no MCP server.
All data below is SYNTHETIC (made-up skills, statements and example.org urls), shaped like the MCP tool results."""

import asyncio
import re

from pathway_atlas import interview as iv
from pathway_atlas.prep_mode import render_facts

URL = re.compile(r"\[(https?://[^\]]+)\]")


def _ref(title):
    return {"id": f"synthetic:{title}", "kind": "skill", "title": title, "source_id": "synthetic"}


def _step(title, requested, needed_for=()):
    return {"skill": _ref(title), "url": f"https://example.org/card/{title}", "requested": requested,
            "input": title if requested else None, "has_graph_data": True,
            "needed_for": [{"needed_for": _ref(n)} for n in needed_for]}


def _prep(title, n_ev, n_ps):
    ev = [{"statement": f"Synthetic source {k} lists '{title}' as essential for Example Job.",
           "url": f"https://example.org/{title}/ev{k}", "card_id": "x", "source_id": "synthetic"} for k in range(n_ev)]
    ps = [{"title": f"Practice site {k}", "verdict": "GREEN", "use": "questions",
           "url": f"https://example.org/{title}/practice{k}"} for k in range(n_ps)]
    return {"skill": {"title": title, "text": f"{title} definition."}, "importance": {"esco": "essential"},
            "evidence": ev, "practice_sources": ps}


def synthetic_gather():
    plan = {"steps": [_step("HTML", False, ["Web APIs"]), _step("SQL", True), _step("Web APIs", True),
                      _step("Django", True), _step("Docker", True)],
            "skipped": [{"input": "Python", "reason": "already known"},
                        {"input": "Teamwork", "reason": "not confidently linked"}]}
    prep = [_prep("SQL", 3, 2), _prep("Web APIs", 2, 1), _prep("Django", 3, 2), _prep("Docker", 1, 0)]
    unmatched = [{"requirement": "Good communication", "near": ["communicate"]}]
    return {"job": "Example Job", "plan": plan, "prep": prep, "unmatched": unmatched, "targets": ["SQL"],
            "steps": [], "facts": render_facts("Example Job", plan, prep, unmatched)}


def test_brief_is_shorter_and_every_url_comes_from_the_tools():
    g = synthetic_gather()
    b = iv.brief(g, g["prep"][:3])
    full = g["facts"]
    assert len(b.splitlines()) < len(full.splitlines()) / 2
    assert URL.findall(b) and set(URL.findall(b)) <= set(URL.findall(full))
    for line in b.splitlines():  # every skill line with a fact carries that fact's url
        if line[:2] in {"1.", "2.", "3."}:
            assert "lists '" in line and URL.search(line)
    assert "Other gap skills (not in this interview): Docker" in b
    assert "1 prerequisite(s) to learn first; 1 skill(s) not planned; 1 posting line(s) not matched" in b
    assert "Already known (skipped): Python" in b


def test_brief_skill_without_evidence_has_no_url():
    g = synthetic_gather()
    g["prep"][0]["evidence"] = []
    line = iv.brief(g, g["prep"][:1]).splitlines()[3]
    assert line == "1. SQL: no importance data in our sources (2 practice link(s))"


def _run(monkeypatch, **kw):
    g = synthetic_gather()

    async def fake_gather(posting, known, log):
        return g

    monkeypatch.setattr(iv, "gather", fake_gather)
    monkeypatch.setattr(iv, "json_chat", lambda *a: {"question": "Synthetic question?"})
    said = []
    out = asyncio.run(iv.interview("posting", [], lambda _: "quit", said.append, verbose=False, **kw))
    return g, said, out


def test_interview_shows_brief_by_default(monkeypatch):
    g, said, out = _run(monkeypatch)
    assert said[0] == iv.brief(g, g["prep"][:3])
    assert out["facts"] == g["facts"]  # full facts still returned


def test_interview_details_shows_full_facts(monkeypatch):
    g, said, _ = _run(monkeypatch, details=True)
    assert said[0] == g["facts"]


def test_summary_keeps_skipped_and_unreached_skills_with_practice_links():
    prep = [_prep("SQL", 1, 1), _prep("Docker", 1, 1), _prep("Django", 1, 1)]
    results = [{"skill": "SQL", "question": "q", "verdict": "good"},
               {"skill": "Docker", "question": "q", "verdict": "skipped"}]  # user quit before Django
    s = iv.summary(results, prep)
    assert "- SQL: good" in s and "SQL/practice0" not in s  # answered well: no links needed
    assert "- Docker: skipped" in s and "Docker/practice0" in s
    assert "- Django: not reached" in s and "Django/practice0" in s
