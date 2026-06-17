# Runbook

## Start locally

```powershell
cd "C:\Users\you\Documents\Revue Financiere\finlens-auditor"
uv sync
uv run uvicorn app.main:app --reload --port 8765
```

Open `http://127.0.0.1:8765`.

## Run without LLM

Choose `Sans LLM`. This mode keeps all review logic deterministic and local. It is useful for validating uploads, OCR readiness, quality scoring, and exports.

## Add corpus and source of truth

- Put files or a whole folder in `Corpus de revue`.
- Put contracts, budgets, donor rules, or approved reference files in `Source de verite`.
- If no source of truth is provided, FinLens skips the comparison stage and still performs OCR, quality, and document analysis.

## Run with Ollama

1. Start Ollama.
2. Pull a model, for example `qwen3:8b`.
3. Choose `Ollama local GPU/CPU`.
4. Use endpoint `http://127.0.0.1:11434`.

For the current laptop profile, `qwen3:8b` is a reasonable default and `qwen3:4b` is a faster fallback.

## Run with a network or API model

Choose `API ou serveur reseau`, then set:

- Endpoint: OpenAI-compatible base URL ending in `/v1`
- Model: provider model name
- API key: optional for local servers, required for most hosted APIs

## Large reviews

For thousands of documents, run a pilot batch first:

1. Upload 20 to 100 representative files.
2. Check preflight warnings, OCR coverage, stage timing, and quality grades.
3. Review the risk queue and confirm that top signals are useful.
4. Adjust OCR languages and LLM model.
5. Run the full batch only after timing and output quality are acceptable.

## Review and export

1. Open `File de risques`.
2. Work high severity risks first.
3. Mark each signal as `A revoir`, `Valide`, or `Ignore`.
4. Open `Exports`.
5. Use JSON for automation or Markdown for an audit memo.
