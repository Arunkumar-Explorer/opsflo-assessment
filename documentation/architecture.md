# Architecture

## Task 1

```mermaid
flowchart LR
    A[User complaint] --> B[Keyword classifier]
    B --> C[Priority assignment]
    C --> D[Structured MaintenanceResult]
    D --> E[Parameterised SQLite insert]
    E --> F[JSON response]
```

The Task 1 CLI accepts an argument or interactive text, classifies the complaint,
creates a validated dataclass, inserts it into SQLite, and prints JSON.

## Task 5

```mermaid
flowchart LR
    A[User query] --> B[OpenAI-compatible chat provider]
    B --> C[Tool decision]
    C --> D[Strict argument validation]
    D --> E[Fixed tool executor]
    E --> F[Tool result]
    F --> G[Final LLM response]
    C --> H[No-tool answer]
    F --> I[JSONL execution log]
```
