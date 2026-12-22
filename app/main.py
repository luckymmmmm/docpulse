"""Streamlit user interface. Run with: streamlit run app/main.py"""
from __future__ import annotations

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.parser import SUPPORTED, Document, ParseError, parse_document  # noqa: E402
from app.report import build_report, to_json, to_markdown  # noqa: E402
from app.topic_analyzer import Analysis, analyze, extract_terms  # noqa: E402

INK, ACCENT = "#17324D", "#0F8B8D"


@st.cache_data(show_spinner="Reading the document…")
def load(data: bytes, filename: str) -> Document:
    return parse_document(data, filename)


def charts(analysis: Analysis, words: list[int]) -> None:
    labels = [f"{i}. {t[:40]}" for i, t in enumerate(analysis.section_titles, 1)]
    donut = go.Figure(go.Pie(labels=labels, values=words, hole=0.55, textinfo="percent",
                             textposition="inside", sort=False))
    donut.update_layout(title="Share of the text", height=max(420, 22 * len(labels)))
    st.plotly_chart(donut)

    if not analysis.terms:
        st.info("Add topic terms in the sidebar to see the coverage heatmap.")
        return
    heat = go.Figure(go.Heatmap(z=analysis.counts, x=labels, y=analysis.terms, zmin=0,
                                colorscale=[[0, "#F1F5F8"], [0.5, ACCENT], [1, INK]]))
    heat.update_layout(title="Topic coverage by section", height=max(380, 40 * len(analysis.terms)))
    st.plotly_chart(heat)


def main() -> None:
    st.set_page_config(page_title="DocPulse", page_icon="📄", layout="wide")
    st.title("DocPulse")
    st.write("Check how balanced a written work is and whether it actually covers its topic.")

    uploaded = st.sidebar.file_uploader("Upload a document", type=[s[1:] for s in SUPPORTED])
    if uploaded is None:
        st.info("Upload a .docx, .pdf, .md or .txt file.")
        return
    try:
        document = load(uploaded.getvalue(), uploaded.name)
    except ParseError as error:
        st.error(str(error))
        return

    edited = st.sidebar.text_area(
        "Topic terms (one per line)",
        "\n".join(extract_terms(document.title)),
        key=f"terms-{document.filename}-{document.title}",
        height=180,
    )
    analysis = analyze(document, edited.splitlines())

    st.subheader(document.title)
    for warning in document.warnings:
        st.warning(warning)
    values = {
        "Words": document.word_count, "Sections": len(document.sections),
        "Figures": document.figures, "Tables": document.tables,
        "Citations": document.citations, "Topic coverage": f"{analysis.coverage_percent}%",
    }
    for column, (label, value) in zip(st.columns(len(values)), values.items()):
        column.metric(label, value)

    if analysis.missing:
        st.error("Missing from the body: " + ", ".join(analysis.missing))
    for note in analysis.observations:
        st.markdown(f"- {note}")

    charts(analysis, [s.word_count for s in document.sections])

    with st.expander("Section hierarchy"):
        st.dataframe(
            [{"Section": "— " * (s.level - 1) + s.title, "Words": s.word_count, "Share %": p}
             for s, p in zip(document.sections, analysis.shares)],
            hide_index=True,
        )

    report = build_report(document, analysis)
    stem = Path(document.filename).stem
    first, second = st.columns(2)
    first.download_button("Download Markdown report", to_markdown(report),
                          f"{stem}_report.md", "text/markdown", width="stretch")
    second.download_button("Download JSON report", to_json(report),
                           f"{stem}_report.json", "application/json", width="stretch")


if __name__ == "__main__":
    main()
