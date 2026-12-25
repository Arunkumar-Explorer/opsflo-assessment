# Demo web UI and Render deployment

This is a small, clearly labeled demo wrapper around the existing Task 1 and Task 5
code. It is not deployed or published.

## What the UI does

- Task 1 posts each complaint to the existing classifier and stores it in SQLite.
  The web API returns only the current request's result; there is no endpoint for
  reading a shared complaint history or other users' records.
- The UI asks users to use sample, non-sensitive data. Request bodies are limited to
  16 KiB, individual fields are limited by character count, and submissions are
  limited to 10 per minute per observed client address.
- Task 1 retains at most 500 complaints in SQLite; older rows are deleted as new
  records arrive. This is a shared, best-effort demo cap, not durable retention.
- SQLite is stored at `OPSFLO_DB_PATH`, defaulting to the operating system temporary
  directory. Render is configured to use `/tmp/opsflo-demo/maintenance.db`. This
  filesystem is ephemeral: records can disappear after a restart, redeploy, or
  instance replacement.
- Task 5 calls the existing `run_tool_calling_query` executor with `OfflineMockProvider`.
  The UI and API mark this as `offline_mock`, and `live_llm` is always false. The
  mock recognizes a few explicit input patterns; it is not an LLM and makes no network
  request. It uses no credentials. The existing Task 5 CLI remains unchanged and is
  separate from this demo.
- Submitted text and credentials are not logged by the web application. Request
  validation and internal errors return generic messages without echoing submitted
  input. Avoid putting sensitive information into a public demo regardless.

## Local commands (when dependencies are available)

From the project root:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn webapp:app --reload
```

Open `http://127.0.0.1:8000`. Health check: `http://127.0.0.1:8000/health`.
The app also accepts `OPSFLO_DB_PATH` to choose another SQLite file path.
For the test suite, install `requirements-test.txt` instead; it includes the
runtime requirements and pinned TestClient dependency.

## Render configuration

`render.yaml` describes a free Render web service and pins Python 3.12.8. After importing the project into
Render, the intended build and start commands are:

```text
pip install -r requirements.txt
uvicorn webapp:app --host 0.0.0.0 --port $PORT
```

The service provides a `/health` check. Render supplies the public HTTPS URL after
the service is actually deployed; no shareable link exists yet.

No API key or other secret is needed for either web demo feature. No credentials
should be configured for this offline-only Task 5 UI. The web requirements are
pinned in the root `requirements.txt`; the task CLI requirements remain stdlib-only.

## Limits before public use

- This demo has no authentication, authorization, CSRF protection, abuse monitoring,
  or durable database.
- The in-memory rate limiter is process-local and can be affected by a shared proxy
  address; it is not a substitute for edge-level controls and may reset on restart.
- The 500-row cap bounds stored records, but transient SQLite writes and filesystem
  usage still depend on the host's available temporary storage.
- Do not add a complaint-history endpoint without user authorization and access
  controls.
- Ephemeral SQLite is for demonstration only. Use a managed persistent database
  with access controls and migrations for retained data.
- The mock Task 5 tool selection only accepts a limited set of explicit phrasings.
- The web UI intentionally does not expose live LLM integration.
- Dependencies and Render deployment were not installed, network-checked, or run
  as part of this workspace-only preparation.
