# Task 5 - Structured Tool Calling

This task defines three Python tools and calls them through an OpenAI-compatible
tool-calling API.

## Run

Set `LLM_API_KEY` and optionally `LLM_BASE_URL` and `LLM_MODEL`, then run:

```powershell
python -m task5.main "Calculate downtime for 5 hours at 2000 per hour"
python -m task5.main "Estimate repair cost with 5000 parts and 3000 labour"
python -m task5.main "Summarize this maintenance report: The motor stopped. The bearing is damaged."
python -m task5.main "What is preventive maintenance?"
```

## Safety and validation

- Unknown tools are rejected.
- Argument JSON must be an object.
- Required fields and additional properties are enforced.
- Numbers must be finite, numeric (not booleans), and within configured bounds.
- Strings must have permitted length and cannot be blank.
- Python execution is limited to a fixed name-to-function map.

## Mock testing

No API key is needed for tests:

```powershell
python -m unittest discover -s tests -v
```

The unit tests use a mock `ChatProvider`; Task 5 sample outputs and logs are
offline simulations. They are never presented as live LLM verification.
