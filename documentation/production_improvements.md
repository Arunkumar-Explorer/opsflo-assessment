# Production Improvements

## Task 1

- Authenticate users and authorize record access.
- Train or evaluate an LLM/classifier on labeled complaints and monitor drift.
- Use PostgreSQL and migrations for concurrent production workloads.
- Add audit history, retention policy, sensitive-data redaction, and human review for `High` incidents.
- Add idempotency and a message queue for reliable incident ingestion.

## Task 5

- Add structured provider SDK support and provider-neutral adapters.
- Retry transient provider failures with bounded exponential backoff.
- Use stricter JSON Schema or Pydantic validation and detailed validation diagnostics.
- Add permission checks and per-tool allowlists, timeouts, and rate limits.
- Add redaction and retention controls to logs; never log secrets or unnecessary personal data.
- Add tracing, metrics, circuit breakers, provider fallbacks, and replayable execution records.
- Add dry-run/approval modes for consequential tools.
