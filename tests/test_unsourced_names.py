# SYNTHETIC test data: answers and tool texts below were written by hand for this test.
from pathway_atlas.agent import unsourced_names


def test_site_named_but_not_in_tool_results_is_flagged():
    answer = "Practise SQL on pgexercises, then try Kaggle Learn and a YouTube course."
    tools = ["Practice: pgexercises [https://pgexercises.com/] (GREEN)"]
    assert unsourced_names(answer, tools) == ["Kaggle", "YouTube"]


def test_site_that_a_tool_returned_is_not_flagged():
    answer = "Use freeCodeCamp for JavaScript."
    tools = ["freeCodeCamp JavaScript curriculum [https://www.freecodecamp.org/learn] (GREEN)"]
    assert unsourced_names(answer, tools) == []


def test_red_sites_are_left_to_the_red_check():
    assert unsourced_names("Avoid LeetCode for now.", []) == []


def test_word_boundary_no_false_match_inside_other_words():
    # "edX" must not match inside "codex"; "Medium" must not match "intermediate".
    assert unsourced_names("Use a codex; this is intermediate level.", []) == []


def test_case_insensitive_and_reported_once():
    assert unsourced_names("kaggle datasets. Kaggle again.", []) == ["Kaggle"]
