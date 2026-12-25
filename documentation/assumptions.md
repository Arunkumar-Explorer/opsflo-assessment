# Assumptions

## Task 1

- A rule-based classifier is sufficient for this assessment baseline.
- Complaint text is ordinary natural language, not HTML or another document format.
- The category with exactly one matching keyword family is the unambiguous category.
- A complaint with multiple or no category matches is `Unknown`, unless it explicitly
  describes damaged, frayed, cut, broken, or exposed electrical wiring/cable.
- Priority rules prioritize explicit safety, downtime, and failure language.
- A complaint combining wiring/cable language with damage language (for example, "wiring is damaged") is treated as contextual electrical damage and assigned `High`, matching the guide's illustrative case.
- SQLite is sufficient for a local demonstration and small data volume.

## Task 5

- The LLM is responsible for tool selection and natural-language argument extraction.
- Python is authoritative for calculations and deterministic report summarization.
- Every tool argument must satisfy the strict local schemas before execution.
- A provider exposing the OpenAI-compatible `/chat/completions` interface supports this project.
- Tool calls are stateless and have no authentication or authorization requirements in the demo.
