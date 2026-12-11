"""Fact wording in prep.evidence: zero counts are left out, hand-written cards give no importance.
All cards below are SYNTHETIC (made-up titles, occupations and example.org urls). No search, no model."""

from pathway_atlas.prep import evidence


def _esco(title, essential=(), optional=()):
    return {"id": f"esco:{title}", "source_id": "esco", "title": title, "url": f"https://example.org/esco/{title}",
            "metadata": {"essential_for": list(essential), "optional_for": list(optional)}}


def _onet(title, hot=(), demand=(), listed=()):
    return {"id": f"onet:{title}", "source_id": "onet", "title": title, "url": f"https://example.org/onet/{title}",
            "metadata": {"hot_for": list(hot), "in_demand_for": list(demand), "listed_for": list(listed)}}


def _statements(cards, occ=None):
    return [f["statement"] for f in evidence(cards, occ)[1]]


def test_esco_zero_counts_are_left_out():
    only_optional = _statements([_esco("Synthetic SQL", optional=["Job A", "Job B"])])
    assert only_optional == ["ESCO lists 'Synthetic SQL' as optional for 2 occupations in our map."]
    only_essential = _statements([_esco("Synthetic Git", essential=["Job A"])])
    assert only_essential == ["ESCO lists 'Synthetic Git' as essential for 1 occupation in our map."]
    both = _statements([_esco("Synthetic Docker", essential=["Job A"], optional=["Job B", "Job C"])])
    assert both == [("ESCO lists 'Synthetic Docker' as essential for 1 occupation and optional for 2 occupations "
                     "in our map.")]


def test_no_statement_ever_says_for_0():
    cards = [_esco("S1", optional=["Job A"]), _esco("S2", essential=["Job A"]),
             _onet("T1", hot=["Job A"]), _onet("T2", demand=["Job A"]), _onet("T3", listed=["Job A"])]
    for occ in (None, {"esco": {"title": "Other Job"}, "onet": {"title": "Other Job"}}):
        for s in _statements(cards, occ):
            assert " 0 " not in s and "for 0" not in s, s


def test_card_with_no_occupations_gives_no_fact():
    assert _statements([_esco("Lonely skill"), _onet("Lonely tool")]) == []


def test_onet_listed_but_not_flagged_is_worded_as_such():
    occ = {"esco": None, "onet": {"title": "Example Job"}}
    importance, facts = evidence([_onet("Synthetic Tool", listed=["Example Job"])], occ)
    assert importance["onet"] == "listed (not flagged in demand)"
    assert "in demand for Example Job" not in facts[0]["statement"]
    assert "listed (not flagged in demand) for Example Job" in facts[0]["statement"]


def test_onet_flags_for_the_job():
    occ = {"esco": None, "onet": {"title": "Example Job"}}
    importance, facts = evidence([_onet("Synthetic Tool", hot=["Example Job"], demand=["Example Job"])], occ)
    assert importance["onet"] == "in demand + hot technology"
    assert facts[0]["url"] == "https://example.org/onet/Synthetic Tool"


def test_esco_level_for_the_job_and_not_listed():
    occ = {"esco": {"title": "Example Job"}, "onet": None}
    imp, facts = evidence([_esco("Synthetic SQL", essential=["Example Job"])], occ)
    assert imp["esco"] == "essential"
    assert facts[0]["statement"] == "ESCO lists 'Synthetic SQL' as an essential skill for Example Job."
    imp, _ = evidence([_esco("Synthetic SQL", optional=["Job B"])], occ)
    assert imp["esco"] == "not listed for Example Job"


def test_hand_written_card_has_no_importance_and_no_fact():
    card = {"id": "hand-written:tool:x", "source_id": "hand-written", "title": "Synthetic X",
            "url": "https://example.org/hw/x", "metadata": {}}
    occ = {"esco": {"title": "Example Job"}, "onet": {"title": "Example Job"}}
    assert evidence([card], occ) == ({}, [])


def test_onet_counts_use_singular_for_one():
    statements = _statements([_onet("T1", hot=["Job A"], demand=["Job A", "Job B"]), _onet("T2", listed=["Job A"])])
    assert statements == [
        "O*NET lists 'T1' as a hot technology for 1 occupation and in demand for 2 occupations in our map.",
        "O*NET lists 'T2' for 1 occupation in our map, without an in-demand or hot-technology flag.",
    ]
