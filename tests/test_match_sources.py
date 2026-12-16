"""prep.match_sources: which practice sources attach to a card. SYNTHETIC cards and sources (example.org)."""

from pathway_atlas.prep import match_sources


def _card(cid, title):
    return {"id": cid, "title": title, "metadata": {"alt_labels": []}}


C, CSHARP = _card("synthetic:tool:c", "C"), _card("synthetic:tool:c-sharp", "C#")
DOCS_C = {"id": "c-docs", "url": "https://example.org/c", "card_ids": ["synthetic:tool:c"]}
TERM_C = {"id": "c-term", "url": "https://example.org/t", "skills": ["c"]}


def test_card_ids_match_only_that_card():
    assert match_sources([C], [DOCS_C]) == [DOCS_C]
    assert match_sources([CSHARP], [DOCS_C]) == []


def test_a_one_letter_skill_term_also_hits_c_sharp():
    # why card_ids exists: '#' is not a word character, so the term "c" matches the title "C#"
    assert match_sources([CSHARP], [TERM_C]) == [TERM_C]


def test_generic_suffix_twins():
    from pathway_atlas.prep import is_twin
    esco = {"source_id": "esco", "title": "Jenkins (tools for software configuration management)"}
    onet = {"source_id": "onet", "title": "Jenkins CI"}
    assert is_twin(esco, onet)
    assert is_twin({"source_id": "esco", "title": "Ansible"}, {"source_id": "onet", "title": "Ansible software"})
    assert not is_twin({"source_id": "esco", "title": "SAP"}, {"source_id": "onet", "title": "SAP ERP"})
