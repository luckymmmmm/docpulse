"""Turn .docx, .pdf, .md and .txt files into a title and a flat list of sections."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path

SUPPORTED = (".docx", ".pdf", ".md", ".txt")
MAX_BYTES = 20 * 1024 * 1024
MIN_WORDS_PER_PDF_PAGE = 20

WORD_RE = re.compile(r"[^\W\d_]+(?:['’ʼ-][^\W\d_]+)*")
MD_HEADING = re.compile(r"^(#{1,6})\s+(.+?)(?:\s+#+)?\s*$")
NUMBERED = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+([^\W\d_].{1,90})$")
# Common section names, including Ukrainian ones, because input may be in either language.
NAMED = re.compile(
    r"^(abstract|introduction|methods?|methodology|results|discussion|conclusions?|"
    r"references|bibliography|works cited|appendix(?: \w)?|chapter \d+.*|"
    r"анотація|вступ|висновки|список (?:використаних )?(?:джерел|літератури)|"
    r"додат(?:ок|ки)(?: \w)?|розділ \d+.*)$",
    re.IGNORECASE,
)
REFERENCES = re.compile(
    r"^(?:\d+\.?\s*)?(references|bibliography|works cited|sources|"
    r"список (?:використаних )?(?:джерел|літератури)|використані джерела)\b",
    re.IGNORECASE,
)
TOPIC_MARKER = re.compile(r"^(?:topic|title|subject|on the topic|тема|на тему)\s*[:\-—]?\s*(.*)$", re.IGNORECASE)
BOILERPLATE = re.compile(
    r"university|institute|ministry|faculty|department|college|student|"
    r"університет|інститут|міністерство|факультет|кафедра|студент",
    re.IGNORECASE,
)


class ParseError(Exception):
    """A readable, user-facing parsing failure."""


@dataclass
class Section:
    title: str
    level: int = 1
    text: str = ""

    @property
    def word_count(self) -> int:
        return count_words(self.text)

    @property
    def is_references(self) -> bool:
        return bool(REFERENCES.match(self.title))


@dataclass
class Document:
    filename: str
    title: str
    sections: list[Section]
    figures: int = 0
    tables: int = 0
    citations: int = 0
    warnings: list[str] = field(default_factory=list)

    @property
    def word_count(self) -> int:
        return sum(s.word_count for s in self.sections)


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def parse_document(data: bytes, filename: str) -> Document:
    """Parse raw file bytes. Raises ParseError with an actionable message."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ParseError(f"Unsupported file type '{suffix}'. Use one of: {', '.join(SUPPORTED)}.")
    if not data:
        raise ParseError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise ParseError("The file is larger than 20 MB.")

    explicit_title, docx_tables, warnings = "", 0, []
    if suffix == ".docx":
        blocks, explicit_title, docx_tables = _read_docx(data)
    elif suffix == ".pdf":
        blocks, warnings = _read_pdf(data)
    else:
        text, warnings = _decode(data)
        blocks = _blocks_from_text(text, markdown=suffix == ".md")

    if not any(count_words(text) for _, text in blocks):
        raise ParseError("No readable text was found in the document.")

    title = explicit_title or _guess_title(blocks) or Path(filename).stem.replace("_", " ")
    sections = _build_sections(blocks, title)
    if len(sections) == 1:
        warnings.append("No section hierarchy was detected. Use heading styles or numbered headings.")

    full = "\n".join(text for _, text in blocks)
    return Document(
        filename=filename,
        title=title,
        sections=sections,
        figures=_count_labels(full, r"figure|fig\.|рисунок|рис\."),
        tables=max(docx_tables, _count_labels(full, r"table|таблиц[яію]|табл\.")),
        citations=_count_citations(sections),
        warnings=warnings,
    )


def _count_labels(text: str, names: str) -> int:
    """Count distinct numbered figures or tables mentioned in the text."""
    return len(set(re.findall(rf"(?<!\w)(?:{names})\s*(\d+(?:\.\d+)*)", text, re.IGNORECASE)))


def _count_citations(sections: list[Section]) -> int:
    body = "\n".join(s.text for s in sections if not s.is_references)
    numeric = re.findall(r"\[\d+(?:\s*[,;–-]\s*\d+)*(?:,\s*p{1,2}\.\s*\d+)?\]", body)
    author_year = re.findall(r"\([^\W\d_][^()\n]{1,60},\s*(?:19|20)\d{2}[a-z]?\)", body)
    return len(numeric) + len(author_year)


def _decode(data: bytes) -> tuple[str, list[str]]:
    for encoding in ("utf-8-sig", "utf-16"):
        if encoding == "utf-16" and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
            continue
        try:
            return data.decode(encoding), []
        except UnicodeDecodeError:
            pass
    if b"\x00" in data:
        raise ParseError("The file looks binary, not plain text.")
    return data.decode("cp1251", errors="replace"), ["File is not UTF-8; decoded as Windows-1251."]


def _heading_level(line: str) -> int | None:
    """Heuristic heading detection for plain text and PDF lines."""
    if len(line) > 100 or line.endswith((".", ",", ";", ":")):
        return None
    if NAMED.match(line):
        return 1
    match = NUMBERED.match(line)
    if match and match.group(2)[0].isupper():
        return match.group(1).count(".") + 1
    if line.isupper() and 1 < len(line.split()) <= 10:
        return 1
    return None


def _blocks_from_text(text: str, markdown: bool) -> list[tuple[int, str]]:
    """Return (level, line) pairs; level 0 means body text."""
    blocks, fenced = [], False
    for raw in text.splitlines():
        line = raw.strip()
        if markdown and line.startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if not line or fenced:
            continue
        if markdown:
            match = MD_HEADING.match(line)
            blocks.append((len(match[1]), match[2].strip("*_ ")) if match else (0, line))
        else:
            blocks.append((_heading_level(line) or 0, line))
    return blocks


def _read_docx(data: bytes) -> tuple[list[tuple[int, str]], str, int]:
    from docx import Document as load_docx
    from docx.table import Table

    try:
        doc = load_docx(io.BytesIO(data))
        blocks, title, tables = [], "", 0
        for item in doc.iter_inner_content():
            if isinstance(item, Table):
                tables += 1
                blocks += [(0, " ".join(c.text for c in row.cells)) for row in item.rows]
                continue
            text = item.text.strip()
            if not text:
                continue
            style = item.style.name if item.style is not None else ""
            heading = re.match(r"Heading (\d)", style)
            if style == "Title" and not title:
                title = text
            else:
                blocks.append((int(heading[1]) if heading else _heading_level(text) or 0, text))
    except Exception as exc:  # python-docx raises many unrelated types on damaged files
        raise ParseError("Could not read the DOCX file. It may be damaged or protected.") from exc
    return blocks, title, tables


def _read_pdf(data: bytes) -> tuple[list[tuple[int, str]], list[str]]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ParseError("The PDF is password protected. Upload an unlocked copy.")
        pages = [page.extract_text() or "" for page in reader.pages]
    except ParseError:
        raise
    except Exception as exc:
        raise ParseError("Could not read the PDF. It may be damaged; try exporting it again.") from exc

    if not pages or sum(map(count_words, pages)) < MIN_WORDS_PER_PDF_PAGE * len(pages):
        raise ParseError("The PDF has little or no text layer (likely scanned). Run OCR or upload DOCX.")
    empty = sum(1 for p in pages if not p.strip())
    warnings = [f"{empty} page(s) have no extractable text."] if empty else []
    warnings.append("PDF headings are detected heuristically; check the section list.")
    return _blocks_from_text("\n".join(pages), markdown=False), warnings


def _guess_title(blocks: list[tuple[int, str]]) -> str:
    """Prefer an explicit topic line, then the first meaningful title-page line or heading."""
    head = blocks[:30]
    for index, (_, line) in enumerate(head):
        match = TOPIC_MARKER.match(line)
        if match:
            value = match[1] or (head[index + 1][1] if index + 1 < len(head) else "")
            if value.strip("«»\"“” "):
                return value.strip("«»\"“” ")
    for level, line in head[:15]:
        usable = 2 <= count_words(line) <= 25 and not line.endswith(".")
        # Institution names are skipped on title pages, but not in mixed-case headings.
        boilerplate = BOILERPLATE.search(line) and (level == 0 or line.isupper())
        if usable and not boilerplate and not NAMED.match(line) and not NUMBERED.match(line):
            return line
    return next((line for level, line in head if level), "")


def _build_sections(blocks: list[tuple[int, str]], title: str) -> list[Section]:
    sections = [Section("Front matter", 1)]
    in_references = False
    for level, line in blocks:
        # Numbered bibliography entries must not be mistaken for headings.
        if level and not (in_references and NUMBERED.match(line)):
            sections.append(Section(line, level))
            in_references = sections[-1].is_references
        else:
            sections[-1].text += line + "\n"
    kept = [
        s for s in sections
        if not (s.title == "Front matter" and not s.text) and not (s.title == title and not s.text)
    ]
    return kept or sections
