"""Rule-based pieces with no model: jobs.pick (requirement line -> skills), the agent's decline/repair rule and
the practice-set guard. All inputs are SYNTHETIC (made-up answers, cards and example.org urls); the one model
call in the repair turn is replaced by a stub."""

import asyncio

from pathway_atlas import agent
from pathway_atlas.jobs import pick
from pathway_atlas.prep_mode import clean_practice


def _card(title, *alts):
    return {"id": f"synthetic:{title}", "title": title, "metadata": {"alt_labels": list(alts)}}


def test_pick_prefers_exact_name_over_a_longer_match():
    matches = [_card("SQL Server"), _card("Structured query language SQL")]
    assert pick("SQL", matches) == ["Structured query language SQL"]


def test_pick_takes_every_skill_named_in_the_line():
    assert pick("Python and Django", [_card("Django"), _card("Python"), _card("Flask")]) == ["Django", "Python"]


def test_pick_returns_nothing_for_a_near_but_unrelated_match():
    assert pick("CCNA certification", [_card("Nexpose"), _card("Network scanner")]) == []


def _finish(answer, tool_texts, monkeypatch):
    calls = []

    def fake_chat(model, messages, tools):
        calls.append(messages[-1]["content"])
        return {"content": "Rewritten answer [https://example.org/a]"}
    monkeypatch.setattr(agent, "_chat", fake_chat)
    out = asyncio.run(agent._finish("m", [], answer, [], tool_texts, 1, "done", lambda _m: None))
    return out, calls


TOOLS = ["SQL card [https://example.org/a]"]


def test_short_decline_is_not_repaired(monkeypatch):
    out, calls = _finish("The tools do not cover this topic.", TOOLS, monkeypatch)
    assert not out["repaired"] and calls == []


def test_long_answer_with_a_partial_decline_still_needs_citations(monkeypatch):
    answer = "Learn SQL joins and indexes first. " * 10 + "The tools do not cover salaries."
    assert len(answer) >= 300
    out, calls = _finish(answer, TOOLS, monkeypatch)
    assert len(calls) == 1 and out["repaired"] and out["first_draft"]["no_cite"]
    assert out["answer"] == "Rewritten answer [https://example.org/a]"


def test_red_name_kept_after_repair_is_removed_in_code(monkeypatch):
    def fake_chat(model, messages, tools):
        return {"content": "Use the SQL card [https://example.org/a]\nTry LeetCode too."}
    monkeypatch.setattr(agent, "_chat", fake_chat)
    out = asyncio.run(agent._finish("m", [], "Try LeetCode [https://example.org/a]", [], TOOLS, 1, "done",
                                    lambda _m: None))
    assert out["repaired"] and out["red_removed"] == ["Try LeetCode too."]
    assert "LeetCode" not in out["answer"] and out["red_names"] == []


def test_practice_guard_drops_url_and_red_lines():
    text = "Q1. What is a JOIN?\nSee https://example.org/x\nA1. It combines rows.\nPractise on HackerRank."
    kept, removed = clean_practice(text)
    assert kept == "Q1. What is a JOIN?\nA1. It combines rows."
    assert sorted(removed) == ["Practise on HackerRank.", "See https://example.org/x"]


TOOL = ["Card: Example Skill. Source: https://example.org/skill"]


def test_prep_nudge_fires_when_the_draft_names_a_url_from_memory():
    n = agent.prep_nudge("One link only: best free site for Example Skill.", "https://example.org/other", TOOL, set())
    assert n and "get_prep_material" in n and "https://example.org/other" in n


def test_prep_nudge_fires_when_the_draft_names_a_known_site_not_in_tools():
    assert agent.prep_nudge("How do I learn Example Skill?", "Try Coursera.", TOOL, {"search_resources"})


def test_prep_nudge_keeps_the_practise_keyword_trigger():
    assert agent.prep_nudge("Where can I practise?", "No sites here.", TOOL, set()) == agent.PRACTICE_NUDGE


def test_prep_nudge_stays_quiet_for_a_sourced_draft_or_after_get_prep_material():
    assert agent.prep_nudge("How do I learn it?", "See https://example.org/skill", TOOL, set()) is None
    assert agent.prep_nudge("Where can I practise?", "Try Coursera.", TOOL, {"get_prep_material"}) is None


def test_strip_unknown_urls_keeps_link_text_and_drops_bracket_citations():
    bad = "https://example.org/made-up"
    text = (f"Java [https://example.org/skill], Git [{bad}]\n"
            f"Read [the docs]({bad}) or {bad} today.\n"
            f"Skills: [https://example.org/skill], [{bad}]")
    out = agent.strip_unknown_urls(text, [bad])
    assert bad not in out
    assert out.splitlines() == ["Java [https://example.org/skill], Git",
                                "Read the docs or today.",
                                "Skills: [https://example.org/skill]"]


def test_unknown_url_kept_after_repair_is_removed_in_code(monkeypatch):
    bad = "https://example.org/made-up"
    monkeypatch.setattr(agent, "_chat", lambda model, messages, tools: {"content": f"See [x]({bad}) [https://example.org/skill]"})
    out = asyncio.run(agent._finish("m", [], f"See {bad}", [], TOOL, 1, "done", lambda _m: None))
    assert out["urls_removed"] == [bad] and bad not in out["answer"]
    assert out["answer"] == "See x [https://example.org/skill]" and out["citations"]["unknown_urls"] == []


def test_eval_counts_a_code_removed_url_as_a_failure():
    from pathway_atlas.eval.agent import score
    result = {"answer": "See x [https://example.org/skill]", "steps": [{"tool": "get_prep_material"}],
              "citations": {"cited": 1, "unknown_urls": []}, "red_removed": [], "stopped": "answered",
              "urls_removed": ["https://example.org/made-up"]}
    assert score({"id": "s", "q": "q", "tools": ["get_prep_material"]}, result)["no_unknown"] is False
