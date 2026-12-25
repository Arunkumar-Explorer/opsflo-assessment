# OpsFlo AI Developer Intern Assessment

This workspace implements exactly two assessment tasks:

- **Task 1:** Intelligent Maintenance Agent
- **Task 5:** Structured Tool Calling

The task CLIs use the Python standard library: SQLite for Task 1 and an
OpenAI-compatible HTTP API for Task 5. The separate demo web UI uses pinned FastAPI
and Uvicorn dependencies.

## Selected requirements

Task 1 accepts a natural-language complaint, validates the structured result, assigns
`Electrical`, `Mechanical`, `Sensor`, or `Unknown`, and assigns `Low`, `Medium`, or `High`.
It stores the result in SQLite.

Task 5 exposes `calculate_downtime`, `estimate_repair_cost`, and `generate_summary`.
The LLM receives tool schemas, may choose a tool, supplies JSON arguments, and receives
the executed tool result before a final response. Arguments are strictly validated before
Python execution. Logs contain the model decision, arguments, status, and final result.

## Project structure

```text
task1/
  main.py
  classifier.py
  models.py
  database.py
task5/
  main.py
  functions.py
  schemas.py
  llm_handler.py
  executor.py
  logger.py
webapp.py
web/
  index.html
requirements.txt
render.yaml
tests/
documentation/
sample_inputs/
sample_outputs/
```

## Prerequisites

- Python 3.10 or newer
- The Task 1 and Task 5 CLI logic uses the standard library.
- Install `requirements.txt` to run the web UI; install `requirements-test.txt` to run the web UI tests.
- Task 5 live mode additionally requires an OpenAI-compatible API credential

## Setup

After preparing the environment with the required test dependencies, run:

```powershell
python -m unittest discover -s tests -v
```

No virtual environment or dependency installation is needed for the stdlib implementation.
If you use a virtual environment and prefer to create one, that is optional.

## Environment configuration for live Task 5

Set environment variables in the current PowerShell session. Do not put credentials in source files.

```powershell
$env:LLM_API_KEY = "<secret>"
$env:LLM_BASE_URL = "https://api.openai.com/v1"
$env:LLM_MODEL = "gpt-4o-mini"
```

`OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `OPENAI_MODEL` are also accepted when the
`LLM_*` variables are absent.

## Run Task 1

```powershell
python -m task1.main "Motor wiring is damaged"
python -m task1.main "Temperature sensor is not responding"
python -m task1.main --list
```

The default database is `task1/database/maintenance.db`.

## Run Task 5

With live credentials configured:

```powershell
python -m task5.main "Calculate downtime for 5 hours at 2000 per hour"
python -m task5.main "Estimate repair cost with 5000 parts and 3000 labour"
python -m task5.main "Summarize this maintenance report: The motor stopped. The bearing is damaged."
python -m task5.main "What is preventive maintenance?"
```

The default log is `task5/logs/execution_logs.jsonl`.

## Tests

Install the pinned web test dependencies when preparing a local development
environment:

```powershell
python -m pip install -r requirements-test.txt
```

Then run:

```powershell
python -m unittest discover -s tests -v
```

The tests use an in-memory mock chat provider for Task 5 and a temporary SQLite database
for Task 1. They do not call a live API or require credentials.

## Sample inputs and outputs

- [Task 1 sample inputs](task1/sample_inputs/complaints.txt)
- [Task 1 edge inputs](task1/sample_inputs/edge_complaints.txt)
- [Task 1 normal and edge outputs](task1/sample_outputs/normal_examples.json)
- [Task 1 edge outputs](task1/sample_outputs/edge_examples.json)
- [Task 1 single sample output](task1/sample_outputs/sample_output.json)
- [Task 5 sample inputs](task5/sample_inputs/queries.txt)
- [Task 5 edge inputs](task5/sample_inputs/edge_queries.txt)
- [Task 5 normal mocked outputs](task5/sample_outputs/normal_examples.json)
- [Task 5 edge mocked outputs](task5/sample_outputs/edge_examples.json)
- [Task 5 single simulated output](task5/sample_outputs/sample_output.json)
- [Task 5 simulated execution log](task5/logs/simulated_execution_logs.jsonl)

All Task 5 files under `sample_outputs` and `logs/simulated_execution_logs.jsonl`
are explicitly offline mock/simulation artifacts. They were not produced by or
verified against a live LLM provider.

## Demo web UI (not deployed)

The project includes a small FastAPI UI. Task 1 uses ephemeral SQLite without a
shared-record browsing endpoint. Task 5 is explicitly offline/mock only and does
not use an LLM credential. Data may reset when the service restarts or redeploys.

See [demo deployment instructions](documentation/demo_deployment.md). A Render
configuration is included, but the service has not been published or deployed.
The UI asks for sample non-sensitive data, caps request bodies and submission rates,
and retains no more than 500 Task 1 records in its ephemeral database. The test
dependencies are listed separately in `requirements-test.txt`.

## Architecture

See [architecture](documentation/architecture.md).
