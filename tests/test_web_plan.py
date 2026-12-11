"""Web UI: _ui_plan reshapes the tool results; /api/plan input handling. `gather` (search, Ollama, Qdrant) is
replaced by a SYNTHETIC result, so these run offline. All titles and urls are made up."""

from starlette.testclient import TestClient

from pathway_atlas import web
from pathway_atlas.prep import evidence


def _ref(title):
    return {"id": f"synthetic:{title}", "kind": "skill", "title": title, "source_id": "synthetic"}


def synthetic_gather(skipped=(), occupation=True):
    esco = {"id": "esco:SQL", "source_id": "esco", "title": "SQL", "url": "https://example.org/esco/sql",
            "metadata": {"essential_for": [], "optional_for": ["Job A", "Job B"]}}
    _, facts = evidence([esco], None)  # the real fact wording, from a synthetic card
    plan = {"steps": [{"skill": _ref("HTML"), "url": "https://example.org/card/html", "requested": False,
                       "needed_for": [{"needed_for": _ref("SQL"), "reason": "synthetic reason",
                                       "source": "synthetic", "reviewed_by": "owner"}]},
                      {"skill": _ref("SQL"), "url": "https://example.org/card/sql", "requested": True,
                       "needed_for": []}],
            "skipped": list(skipped), "note": "Synthetic note."}
    if occupation:
        plan |= {"occupation": {"title": "Example Job"}, "occupation_url": "https://example.org/occ",
                 "job_zone": 3}
    prep = [{"skill": {"title": "SQL", "text": "x"}, "importance": {}, "evidence": facts,
             "practice_sources": [{"title": "Practice site", "url": "https://example.org/practice",
                                   "verdict": "GREEN", "use": "questions"}]}]
    return {"job": "Example Job", "plan": plan, "prep": prep,
            "unmatched": [{"requirement": "Good communication", "near": ["communicate"]}]}


def test_ui_plan_shape():
    g = synthetic_gather(skipped=[{"input": "Python", "reason": "already known"},
                                  {"input": "Teamwork", "reason": "not confidently linked"}])
    ui = web._ui_plan(g)
    assert ui["job"] == "Example Job"
    assert ui["occupation"] == {"title": "Example Job", "url": "https://example.org/occ"}
    assert ui["known"] == ["Python"]
    assert ui["not_planned"] == [{"skill": "Teamwork", "reason": "not confidently linked"}]
    assert [(s["title"], s["role"]) for s in ui["steps"]] == [("HTML", "prerequisite"), ("SQL", "gap")]
    assert ui["steps"][0]["before"] == [{"title": "SQL", "reason": "synthetic reason", "source": "synthetic",
                                         "reviewed_by": "owner"}]
    assert ui["skills"][0]["practice"][0]["license"] == ""  # missing optional field -> empty, not an error
    assert ui["unmatched"] == [{"requirement": "Good communication", "near": ["communicate"]}]
    assert ui["note"] == "Synthetic note."


def test_ui_plan_without_occupation():
    ui = web._ui_plan(synthetic_gather(occupation=False))
    assert ui["occupation"] is None and ui["job_zone"] is None


def test_ui_plan_keeps_only_tool_urls_and_no_zero_counts():
    g = synthetic_gather()
    ui = web._ui_plan(g)
    statements = [e["statement"] for s in ui["skills"] for e in s["evidence"]]
    assert statements == ["ESCO lists 'SQL' as optional for 2 occupations in our map."]
    assert not any("for 0" in s for s in statements)
    urls = {s["url"] for s in ui["steps"]} | {e["url"] for s in ui["skills"] for e in s["evidence"]} \
        | {p["url"] for s in ui["skills"] for p in s["practice"]}
    assert urls <= {"https://example.org/card/html", "https://example.org/card/sql",
                    "https://example.org/esco/sql", "https://example.org/practice"}


def _client(monkeypatch, seen):
    async def fake_gather(posting, have, log):
        seen.append((posting, have))
        return synthetic_gather()
    monkeypatch.setattr(web, "gather", fake_gather)
    return TestClient(web.make_app())


def test_api_plan_with_empty_skills_field(monkeypatch):
    seen = []
    r = _client(monkeypatch, seen).post("/api/plan", json={"posting": "Synthetic posting: SQL", "have": " , "})
    assert r.status_code == 200
    assert seen == [("Synthetic posting: SQL", [])]
    assert r.json()["known"] == []  # the page then shows 'none entered'


def test_api_plan_splits_skills_and_rejects_empty_posting(monkeypatch):
    seen = []
    client = _client(monkeypatch, seen)
    client.post("/api/plan", json={"posting": "x", "have": " Python, Git ,"})
    assert seen == [("x", ["Python", "Git"])]
    r = client.post("/api/plan", json={"posting": "   ", "have": "Python"})
    assert r.status_code == 400 and "posting" in r.json()["error"]


def test_page_says_none_entered_for_an_empty_skills_field():
    html = web.PAGE.read_text()
    assert "none entered" in html and 'autocomplete="off"' in html
