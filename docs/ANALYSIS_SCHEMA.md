# Analysis Schema

Each run is exported as JSON from:

```text
/api/runs/{run_id}/export.json
```

## Top-level run

```json
{
  "id": "string",
  "status": "queued|running|completed|failed",
  "options": {
    "llm_mode": "none|ollama|openai_compatible",
    "model": "string|null",
    "endpoint": "string|null",
    "language_hint": "fra+eng+por"
  },
  "documents": [],
  "stages": {},
  "summary": {},
  "risk_queue": [],
  "review_states": {},
  "results": []
}
```

## Result object

```json
{
  "document": {
    "id": "string",
    "file_name": "string",
    "size_bytes": 0,
    "content_type": "string|null"
  },
  "extraction": {
    "status": "ok|ocr_required|ocr_empty|unsupported|error",
    "method": "string",
    "text_chars": 0,
    "page_count": 0,
    "notes": "string"
  },
  "quality": {
    "score": 0,
    "grade": "strong|usable|weak|blocked",
    "issues": [],
    "sha256": "string",
    "signals": {}
  },
  "analysis": {
    "document_type": "invoice|receipt|bank_statement|contract|payroll|financial_tracking|unknown",
    "summary": "string",
    "amounts": [],
    "dates": [],
    "findings": []
  },
  "audit": {
    "severity": "high|medium|low|info",
    "risk_count": 0,
    "primary_amount": {},
    "primary_date": "string|null",
    "action": "string"
  }
}
```

## Summary

```json
{
  "document_total": 0,
  "document_processed": 0,
  "finding_total": 0,
  "risk_total": 0,
    "quality_average": 0,
    "quality_distribution": {},
    "severity_distribution": {},
    "ocr_required": 0,
    "llm_mode": "none|ollama|openai_compatible",
    "evidence_total": 0,
    "source_truth_total": 0,
    "comparison_enabled": true
}
```

## Risk queue

```json
{
  "id": "stable review target id",
  "doc_id": "document id",
  "file_name": "string",
  "type": "ocr|quality|finance|documentary|compliance|system",
  "severity": "low|medium|high",
  "title": "string",
  "detail": "string",
  "evidence": "string",
  "quality_score": 0,
  "review_state": "todo|validated|ignored",
  "action": "recommended reviewer action"
}
```

## Finding

Findings are triage signals. They are designed to help a reviewer prioritize manual validation.

```json
{
  "severity": "low|medium|high",
  "category": "quality|finance|documentary|compliance|system",
  "title": "string",
  "detail": "string",
  "evidence": "short quote or reference"
}
```
