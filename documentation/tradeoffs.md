# Trade-offs

| Decision | Alternative | Reason |
|---|---|---|
| Python standard library | Pydantic and LangChain | Avoided extra dependencies and kept setup reliable in an environment with no package installation |
| SQLite | PostgreSQL | Local, dependency-free, and directly suitable for the assessment |
| Rule-based Task 1 classifier | LLM classifier | Predictable and testable without credentials; explicitly documented limitation |
| OpenAI-compatible HTTP client | Provider SDK | Works with OpenAI and compatible providers using environment configuration |
| Custom strict schema checks | External JSON Schema package | Covers required types, required fields, extra fields, bounds, and length with no installation |
| Extractive summary | External summarization model | Demonstrates deterministic tool execution while remaining usable without model credentials |
| JSON Lines logging | Database or centralized logger | Simple, reviewable, append-only logs for the demo |
