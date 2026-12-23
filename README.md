<div align="center">

# 📄 DocPulse

**Is your paper balanced, and does it really cover its topic?**

[![CI](https://github.com/YOUR_USERNAME/docpulse/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/docpulse/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)

[Features](#-features) • [Quick start](#-quick-start) • [How it works](#-how-it-works) • [Limitations](#-limitations)

</div>

DocPulse is a Streamlit app for reports, essays, theses, lab reports and explanatory notes.

## 🖼 Screenshots

![Overview](docs/assets/overview.png)
![Coverage heatmap](docs/assets/heatmap.png)

## How It Works

DocPulse runs a deterministic four-stage analysis pipeline:

1. **Parsing**: Extracts the document title/topic, section blocks, word counts, and structural markers (figures, tables, citations).
2. **Topic Coverage**: Derives key terms from the title (with stopword filtering) and maps their occurrences across sections to highlight gaps.
3. **Report Assembly**: Aggregates summary metrics into an exportable review structure.
4. **Visualization**: Renders KPIs, section volume/share charts, and a coverage heatmap in Streamlit.

## Project Structure & Responsibilities

- `app/__init__.py` — Marks `app` as a Python package.
- `app/main.py` — Streamlit interface, upload flow, interactive Plotly charts, and export controls.
- `app/parser.py` — Document parsing, section segmentation, word counts, and reference extraction.
- `app/topic_analyzer.py` — Title keyword extraction and per-section coverage matrix generation.
- `app/report.py` — Summary metric aggregation and report formatting.
- `docs/architecture.puml` — System components and data-flow diagram.
- `docs/sequence_flow.puml` — End-to-end processing sequence diagram.
- `docs/erd.puml` — Logical data model for parsed documents and findings.
- `docs/assets/` — Dashboard screenshots referenced in this README (`overview.png`, `heatmap.png`).
- `examples/` — Sample documents (`sample_report.md`, `sample_essay.txt`) for quick demos.
- `tests/` — Automated `pytest` suites (`test_parser.py`, `test_analyzer.py`, `test_app.py`).
- `pytest.ini` — Pytest configuration (`pythonpath = .`, `testpaths = tests`).
- `requirements.txt` — Python dependencies.
- `.streamlit/` — Streamlit app configuration.
- `.github/workflows/` — CI workflows for automated checks.
- `.gitignore` — Ignores virtual environments, caches, and local artifacts.

## ✨ Features

| | Feature | Details |
| --- | --- | --- |
| 📥 | Document upload | `.docx`, `.pdf`, `.md`, `.txt` up to 20 MB |
| 🧭 | Structure detection | Title, section hierarchy, word counts, figures, tables, citations |
| 🎯 | Topic coverage | Editable topic terms, missing terms highlighted |
| 📊 | Visuals | Donut chart of section shares and a coverage heatmap |
| 💾 | Export | Markdown and JSON reports |

## 🚀 Quick start

```bash
git clone https://github.com/luckymmmmm/docpulse.git
cd docpulse
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/main.py
```

Then upload a document in the sidebar. Sample files are in [`examples/`](examples/).

## ⚙ How it works

```mermaid
flowchart LR
  U[Upload] --> P[parser.py]
  P -->|Document| A[topic_analyzer.py]
  P -->|ParseError| E[Error message]
  A -->|Analysis| R[report.py]
  A --> V[Charts in main.py]
  R --> X[Markdown / JSON]
```

PlantUML sources: [architecture](docs/architecture.puml), [sequence flow](docs/sequence_flow.puml), [data model](docs/erd.puml).

## 🗂 Project structure

```text
app/         parsing, analysis, export and UI
docs/        diagrams and screenshots
examples/    sample documents
tests/       pytest suite
.github/     CI workflow
```

## 📐 Metrics

| Metric | Definition |
| --- | --- |
| Share | Section words divided by all extracted words |
| Density | Term mentions per 1,000 section words (JSON export) |
| Coverage | Topic terms found at least once outside the reference list |

## ⚠ Limitations

- Matching is lexical (prefix stemming). It does not understand synonyms or meaning.
- English and Ukrainian are supported heuristically.
- PDF and plain-text headings are guessed; DOCX heading styles give the best results.
- Some reference list headings and inflected figure labels are not recognised yet.
- Scanned PDFs need OCR first.
- Coverage is a hint for revision, not a grade.

## 🔒 Privacy

Files are processed in memory by the server running the app. The app does not save them or call external AI services.

## 🧪 Tests

```bash
python -m pytest
```
