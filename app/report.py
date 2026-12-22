"""Export an analysis as a JSON or Markdown report."""
from __future__ import annotations

import json
from dataclasses import asdict

from app.parser import Document
from app.topic_analyzer import Analysis


def build_report(document: Document, analysis: Analysis) -> dict:
    return {
        "file": document.filename,
        "title": document.title,
        "metrics": {
            "words": document.word_count,
            "sections": len(document.sections),
            "figures": document.figures,
            "tables": document.tables,
            "citations": document.citations,
            "has_references": any(s.is_references for s in document.sections),
            "topic_coverage_percent": analysis.coverage_percent,
        },
        "sections": [
            {"title": s.title, "level": s.level, "words": s.word_count, "share_percent": share}
            for s, share in zip(document.sections, analysis.shares)
        ],
        "topic": asdict(analysis),
        "warnings": document.warnings,
    }


def to_json(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2)


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|")


def _table(header: list, rows: list[list]) -> list[str]:
    lines = [header, ["---"] * len(header), *rows]
    return ["| " + " | ".join(map(_cell, row)) + " |" for row in lines]


def to_markdown(report: dict) -> str:
    topic = report["topic"]
    lines = [f"# DocPulse report: {report['title']}", "", f"Source file: `{report['file']}`", ""]
    lines += ["## Metrics", ""]
    lines += _table(["Metric", "Value"], [[k.replace("_", " "), v] for k, v in report["metrics"].items()])
    lines += ["", "## Structure", ""]
    lines += _table(
        ["#", "Section", "Level", "Words", "Share %"],
        [[i, s["title"], s["level"], s["words"], s["share_percent"]]
         for i, s in enumerate(report["sections"], 1)],
    )
    lines += ["", "## Topic coverage (mentions per section number)", ""]
    numbers = list(range(1, len(report["sections"]) + 1))
    lines += _table(
        ["Term", *numbers, "Body total"],
        [[term, *row, topic["totals"][term]] for term, row in zip(topic["terms"], topic["counts"])],
    )
    for heading, items in (("Observations", topic["observations"]), ("Parser warnings", report["warnings"])):
        lines += ["", f"## {heading}", ""] + ([f"- {item}" for item in items] or ["- None"])
    return "\n".join(lines) + "\n"
