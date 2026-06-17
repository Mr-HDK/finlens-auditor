# Architecture

FinLens Auditor is intentionally local-first. The first version uses a small FastAPI server and a plain browser UI, so it can run on an audit laptop without a Node build chain.

## Runtime flow

```mermaid
flowchart LR
  A["Upload documents"] --> B["Persist local run"]
  B --> C["OCR/text extraction"]
  C --> D["Quality analysis"]
  D --> E["Document analysis"]
  E --> F["Run JSON + Markdown exports"]
  E --> G["Browser dashboard"]
```

## Services

- `ocr.py`: extracts embedded text from PDFs, OCRs scanned PDFs/images when Tesseract is available, and reads spreadsheets into reviewable text.
- `quality.py`: scores evidence readiness using text volume, date/amount/reference signals, OCR noise, and file hash.
- `document_analysis.py`: extracts dates, amounts, type hints, and findings. It uses local heuristics first, then merges LLM findings if a provider is enabled.
- `llm/`: provider boundary for Ollama and OpenAI-compatible APIs.
- `orchestrator.py`: runs the review pipeline document by document and checkpoints results.

## Extension points

- Replace `JsonRunStore` with SQLite or Postgres when collaboration/auth is needed.
- Add a queue such as RQ/Celery for large corpora.
- Add reconciliation services for MIF, bank statements, payroll, and supporting evidence.
- Add export builders for XLSX/PPTX review packs.

## Migration Note

FinLens is designed as a reusable product pipeline for financial document review: inventory, page counts, text extraction, OCR need detection, local or remote LLM extraction, source-of-truth comparison, and financial analysis. It avoids embedding client-specific project data in the repository.
