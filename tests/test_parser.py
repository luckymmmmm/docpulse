import io
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfWriter

from app.parser import ParseError, parse_document

MARKDOWN = b"""# Solar Energy Storage
## Introduction
Solar storage matters [1]. See Figure 1 and Table 1.
```
# not a heading
```
## References
1. Smith J. Batteries. 2020.
"""


def test_markdown_structure_and_markers():
    doc = parse_document(MARKDOWN, "a.md")
    assert doc.title == "Solar Energy Storage"
    assert [s.title for s in doc.sections] == ["Introduction", "References"]
    assert (doc.figures, doc.tables, doc.citations) == (1, 1, 1)


def test_text_topic_line_and_numbered_headings():
    data = b"State University\nTopic: Network Security Basics\n1. Introduction\nText here.\n1.1 Scope\nMore text."
    doc = parse_document(data, "a.txt")
    assert doc.title == "Network Security Basics"
    assert [s.level for s in doc.sections][-2:] == [1, 2]


def test_docx_headings_and_tables():
    source = Document()
    source.add_heading("Cloud Cost Control", 0)
    source.add_heading("Introduction", 1)
    source.add_paragraph("Cloud costs grow quickly.")
    source.add_table(rows=1, cols=1).cell(0, 0).text = "value"
    buffer = io.BytesIO()
    source.save(buffer)
    doc = parse_document(buffer.getvalue(), "a.docx")
    assert doc.title == "Cloud Cost Control"
    assert doc.tables == 1


def test_scanned_pdf_is_rejected():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    with pytest.raises(ParseError, match="scanned"):
        parse_document(buffer.getvalue(), "scan.pdf")


@pytest.mark.parametrize("data,name", [(b"", "a.txt"), (b"x", "a.exe"), (b"bad", "a.pdf"), (b"bad", "a.docx")])
def test_bad_input(data, name):
    with pytest.raises(ParseError):
        parse_document(data, name)


@pytest.mark.parametrize(
    "name,title",
    [
        ("sample_essay.txt", "Ethics of Artificial Intelligence in Healthcare"),
        ("sample_report.md", "Systems Analysis of a University Library Booking Service"),
    ],
)
def test_example_titles(name, title):
    path = Path(__file__).resolve().parents[1] / "examples" / name
    assert parse_document(path.read_bytes(), name).title == title
