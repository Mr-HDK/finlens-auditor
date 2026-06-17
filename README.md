# FinLens Auditor

**Repository name:** `finlens-auditor`

**Description:** Local-first financial audit workbench for OCR, evidence quality review, source-of-truth comparison, and LLM-assisted document triage.

FinLens Auditor is a local-first audit workbench for financial supporting documents. It helps an internal reviewer move from raw files to an actionable review queue:

1. Preflight the document batch
2. Extract text with PDF parsing or OCR
3. Score evidence quality
4. Compare the evidence corpus against optional source-of-truth documents
5. Detect financial and documentary review signals
6. Triage risks, mark review state, and export the audit pack

The app is built for sensitive review work. Files stay local by default, LLM mode is explicit, and findings are treated as triage signals rather than final audit conclusions.

![FinLens Auditor browser check](docs/browser-check.png)

## LLM modes

- `none`: no LLM. Heuristic extraction only. Good for privacy smoke tests.
- `ollama`: local integrated GPU or CPU via Ollama, for example `qwen3:8b`.
- `openai_compatible`: a local network server such as LM Studio/vLLM/llama.cpp, or an API endpoint with the OpenAI chat-completions shape.

## Audit workflow

- Upload the **corpus de revue** as files or as a folder.
- Upload optional **source de verite** files separately for comparison.
- Use the preflight panel to check file count, types, size, OCR readiness, comparison mode, and LLM mode before launch.
- Review the stage progress for upload, extraction, quality scoring, and analysis.
- Work from the risk queue first: high severity, OCR-blocked, weak evidence, missing dates, and reconciliation hints rise to the top.
- Mark each risk as `A revoir`, `Valide`, or `Ignore`.
- Export JSON for downstream automation or Markdown for an audit memo.

## Quick start

```powershell
cd "C:\Users\you\Documents\Revue Financiere\finlens-auditor"
uv sync
uv run uvicorn app.main:app --reload --port 8765
```

Then open:

```text
http://127.0.0.1:8765
```

## Optional OCR dependencies

FinLens can extract embedded PDF text without OCR. For scanned PDFs and images, install:

- Tesseract OCR
- Poppler
- Python packages from this repo (`pytesseract`, `pymupdf`, `pypdf`, `pillow`)

When OCR tools are missing, the app still runs and marks documents as `ocr_required`.

## Repository layout

```text
app/
  main.py                    FastAPI app and API routes
  core/                      Settings, persistence, domain models
  services/                  OCR, quality checks, document analysis
  services/llm/              LLM provider abstraction
  templates/                 Browser UI
  static/                    CSS and client-side JS
docs/
  ARCHITECTURE.md            System design
  ANALYSIS_SCHEMA.md         Output schema
  RUNBOOK.md                 Operations guide
  SECURITY.md                Privacy and risk notes
tests/
  test_quality.py            Unit tests for evidence quality
  test_document_analysis.py  Unit tests for financial extraction
```

## Current status

This is a working local review flow and product repo foundation. Next hardening steps are richer OCR diagnostics, Excel/MIF reconciliation, background queueing for large corpora, authentication, and XLSX/PPTX export packs.

## Limits

- Findings are review signals, not final legal or audit conclusions.
- OCR quality depends on local Tesseract language packs and source scan quality.
- API or network LLM modes send document text to the configured endpoint.
