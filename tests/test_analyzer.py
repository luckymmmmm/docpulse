import json

from app.parser import Document, Section
from app.report import build_report, to_json, to_markdown
from app.topic_analyzer import analyze, count_term, extract_terms


def make_document():
    return Document(
        "a.md",
        "Analysis of Solar Energy Storage",
        [Section("Introduction", 1, "Solar panels and energy."), Section("References", 1, "Storage book.")],
    )


def test_terms_skip_stop_words():
    assert extract_terms("Analysis of the Solar Energy Storage") == ["solar", "energy", "storage"]


def test_inflection_and_phrases():
    assert count_term("system", ["systems", "systemic", "sun"]) == 2
    assert count_term("solar energy", ["solar", "energy", "solar"]) == 1


def test_references_do_not_count_as_coverage():
    result = analyze(make_document())
    assert result.missing == ["storage"]
    assert result.coverage_percent == 66.7


def test_empty_terms():
    assert analyze(make_document(), []).terms == []


def test_exports():
    document = make_document()
    report = build_report(document, analyze(document, ["a|b", "solar"]))
    assert json.loads(to_json(report))["metrics"]["has_references"]
    assert "a\\|b" in to_markdown(report)
