# Audit Workflow

FinLens Auditor is organized around the way an internal auditor reviews supporting documents: prepare the batch, identify weak evidence, triage risks, then export a review trail.

## 1. Preflight

Before launch, check:

- Number of selected corpus files and source-of-truth files
- File types and total size
- OCR readiness for scanned PDFs/images
- LLM mode and endpoint/model
- Blocking warnings such as empty files

For large corpora, run a pilot batch before the full review.

## 2. Processing

Each run tracks four stages:

- `upload`: files persisted locally
- `extraction`: text extracted from PDF, image, spreadsheet, or text file
- `quality`: evidence readiness scored
- `analysis`: documentary and financial signals generated
- `comparison`: corpus documents compared against source-of-truth signals when provided

Stage counters make it easier to see whether a run is progressing or blocked.

## Source Of Truth

Use the separate source-of-truth input for documents that should guide comparison rather than simply join the evidence corpus:

- Contract or grant agreement
- Approved budget
- Donor requirements
- Procurement rules
- Valid project period
- Approved MIF or reference spreadsheet

FinLens extracts dates, amounts, currencies, and text signals from the source-of-truth documents, then uses them to flag comparison risks in the evidence corpus.

## 3. Risk Queue

The risk queue is the auditor's primary worklist. It combines:

- OCR missing or failed
- Weak or blocked evidence quality
- Missing dates or amounts
- Multiple amounts requiring reconciliation
- Comparison signals from source-of-truth checks
- LLM/system failures

Risks are sorted by severity, review state, quality score, and file name.

## 4. Review State

Each risk can be marked:

- `A revoir`: default state for open work
- `Valide`: reviewer accepted or resolved the signal
- `Ignore`: reviewer intentionally excluded the signal

These states are saved in the run JSON.

## 5. Export

Use JSON when another tool needs the full schema. Use Markdown when a reviewer needs a readable audit memo with executive summary, risk queue, and document details.
