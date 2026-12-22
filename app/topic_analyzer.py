"""Topic term extraction, coverage matrix and structure balance metrics."""
from __future__ import annotations

from dataclasses import dataclass

from app.parser import WORD_RE, Document

# English and Ukrainian function words plus generic academic words.
STOP_WORDS = frozenset("""
a an and are as at be by for from in into is it its of on or that the their this to using
use with within without about between via how what why study analysis report essay thesis
paper work research review project laboratory lab development
а але та і й або в у на з із зі до за по про при для від що як це є не чи між через
робота звіт есе тема дослідження аналіз проєкт проект розробка лабораторна курсова
""".split())


@dataclass
class Analysis:
    terms: list[str]
    section_titles: list[str]
    counts: list[list[int]]  # rows are terms, columns are sections
    density: list[list[float]]  # mentions per 1,000 words
    shares: list[float]  # percentage of all words, per section
    totals: dict[str, int]
    missing: list[str]
    coverage_percent: float
    observations: list[str]


def extract_terms(title: str) -> list[str]:
    words = (w.lower() for w in WORD_RE.findall(title))
    return list(dict.fromkeys(w for w in words if len(w) > 2 and w not in STOP_WORDS))


def stem(word: str) -> str:
    """Crude prefix stem that tolerates English and Ukrainian inflection."""
    return word if len(word) <= 4 else word[: max(4, len(word) - 2)]


def count_term(term: str, tokens: list[str]) -> int:
    """Count a word or a phrase of consecutive words."""
    stems = [stem(w.lower()) for w in WORD_RE.findall(term)]
    if not stems:
        return 0

    def matches(token: str, root: str) -> bool:
        return token.startswith(root) if len(root) >= 4 else token == root

    size = len(stems)
    return sum(
        all(map(matches, tokens[i : i + size], stems)) for i in range(len(tokens) - size + 1)
    )


def analyze(document: Document, terms: list[str] | None = None) -> Analysis:
    raw = extract_terms(document.title) if terms is None else terms
    terms = list(dict.fromkeys(t.strip().lower() for t in raw if t.strip()))
    sections = document.sections
    tokens = [
        [w.lower() for w in WORD_RE.findall(f"{'' if s.title == 'Front matter' else s.title}\n{s.text}")]
        for s in sections
    ]
    counts = [[count_term(t, toks) for toks in tokens] for t in terms]
    density = [
        [round(1000 * n / len(toks), 2) if toks else 0.0 for n, toks in zip(row, tokens)]
        for row in counts
    ]
    total_words = document.word_count or 1
    shares = [round(100 * s.word_count / total_words, 1) for s in sections]
    # A term found only in the bibliography does not count as covered.
    totals = {
        t: sum(n for n, s in zip(row, sections) if not s.is_references)
        for t, row in zip(terms, counts)
    }
    missing = [t for t, n in totals.items() if n == 0]
    covered = round(100 * (len(terms) - len(missing)) / len(terms), 1) if terms else 0.0

    notes = []
    if not terms:
        notes.append("No topic terms are defined. Add them manually.")
    if missing:
        notes.append(f"Topic terms never used in the body: {', '.join(missing)}.")
    body = [(s, share) for s, share in zip(sections, shares) if not s.is_references]
    if len(body) < 3:
        notes.append("Fewer than three body sections were found.")
    else:
        notes += [f"'{s.title}' holds {p}% of the text; consider splitting it." for s, p in body if p > 40]
    notes += [f"'{s.title}' is very short ({s.word_count} words)." for s, _ in body if 0 < s.word_count < 30]
    if not any(s.is_references for s in sections):
        notes.append("No reference list section was found.")
    if not document.citations:
        notes.append("No in-text citation markers were found.")

    return Analysis(
        terms, [s.title for s in sections], counts, density, shares,
        totals, missing, covered, notes,
    )
