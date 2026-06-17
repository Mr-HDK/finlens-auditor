# Security And Privacy

FinLens is local-first, but audit documents are sensitive. Use these rules before pushing or sharing the repo.

## Do not commit

- Uploaded documents
- Generated `data/` runs
- ZIP corpora
- Model files
- API keys or `.env`

The `.gitignore` is configured for these defaults.

## LLM data boundary

- `none`: no document text leaves the app.
- `ollama`: document text is sent to the configured Ollama endpoint. Keep this on localhost for the strictest privacy posture.
- `openai_compatible`: document text is sent to the endpoint you provide. Use this only when the data owner approves the destination.

## Evidence posture

The app marks findings as review signals. It does not produce final legal, audit, or compliance conclusions without human validation.

## API keys

Prefer putting API keys in `.env`. The current prototype can accept an API key from the UI for quick testing, but production should move secrets to server-side configuration only.

## Review states

Review states are saved in local run JSON files under `data/`. They are part of the audit trail and should be handled like review work product.
