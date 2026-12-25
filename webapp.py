"""Clearly labeled demo web application; Task 5 is offline-only here."""

import json
import os
import re
import tempfile
import time
from collections import deque
from pathlib import Path
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from task1.classifier import process_complaint
from task1.database import MaintenanceDatabase
from task5.main import run_tool_calling_query


MAX_COMPLAINT_LENGTH = 1500
MAX_QUERY_LENGTH = 2000
MAX_REQUEST_BODY_BYTES = 16 * 1024
MAX_STORED_COMPLAINTS = 500
SUBMISSIONS_PER_WINDOW = 10
RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_DATABASE = Path(tempfile.gettempdir()) / "opsflo-demo" / "maintenance.db"
WEB_DIRECTORY = Path(__file__).resolve().parent / "web"


class RequestBodyLimitMiddleware:
    def __init__(self, app, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope, receive, send) -> None:
        if (
            scope["type"] != "http"
            or scope.get("method") != "POST"
            or scope.get("path") not in ("/api/task1/complaints", "/api/task5/query")
        ):
            await self.app(scope, receive, send)
            return

        content_lengths = [
            value for name, value in scope.get("headers", []) if name.lower() == b"content-length"
        ]
        if len(content_lengths) > 1:
            await self._reject(send, 400, "Invalid request.")
            return
        if content_lengths:
            try:
                content_length = int(content_lengths[0])
            except ValueError:
                await self._reject(send, 400, "Invalid request.")
                return
            if content_length < 0:
                await self._reject(send, 400, "Invalid request.")
                return
            if content_length > self.max_body_bytes:
                await self._reject(send, 413, "Request body is too large.")
                return

        messages = []
        body_size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            body_size += len(message.get("body", b""))
            if body_size > self.max_body_bytes:
                await self._reject(send, 413, "Request body is too large.")
                return
            messages.append(message)
            if not message.get("more_body", False):
                break

        replay = iter(messages)

        async def receive_buffered():
            try:
                return next(replay)
            except StopIteration:
                return {"type": "http.disconnect"}

        await self.app(scope, receive_buffered, send)

    @staticmethod
    async def _reject(send, status_code: int, message: str) -> None:
        body = json.dumps({"status": "error", "error": message}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status_code,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("ascii")),
                    (b"connection", b"close"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


class SubmissionRateLimiter:
    def __init__(
        self,
        limit: int,
        window_seconds: int,
        max_tracked_clients: int = 4096,
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self.max_tracked_clients = max_tracked_clients
        self._events: dict[str, deque[float]] = {}
        self._lock = Lock()
        self._last_full_sweep = 0.0

    def check(self, client_key: str) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            events = self._events.get(client_key)
            if events is None and len(self._events) >= self.max_tracked_clients:
                if now - self._last_full_sweep >= self.window_seconds:
                    expired = [
                        key
                        for key, history in self._events.items()
                        if not history or now - history[-1] >= self.window_seconds
                    ]
                    for key in expired:
                        del self._events[key]
                    self._last_full_sweep = now
                if len(self._events) >= self.max_tracked_clients:
                    return False, self.window_seconds
            if events is None:
                events = self._events.setdefault(client_key, deque())
            while events and now - events[0] >= self.window_seconds:
                events.popleft()
            if len(events) >= self.limit:
                retry_after = max(1, int(self.window_seconds - (now - events[0]) + 0.999))
                return False, retry_after
            events.append(now)
            return True, 0


class ComplaintRequest(BaseModel):
    complaint: str = Field(min_length=1, max_length=MAX_COMPLAINT_LENGTH)

    class Config:
        extra = "forbid"


class ToolQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=MAX_QUERY_LENGTH)

    class Config:
        extra = "forbid"


class OfflineMockProvider:
    """Deterministic fake chat provider that exercises the real tool-call executor."""

    def chat(self, messages: list[dict], tools: list[dict] | None) -> dict:
        if tools is not None:
            query = next(
                (message["content"] for message in reversed(messages) if message["role"] == "user"),
                "",
            )
            tool_call = self._select_tool(query)
            if tool_call is None:
                message = {
                    "role": "assistant",
                    "content": (
                        "This offline demo only simulates the three listed maintenance tools. "
                        "No live LLM was contacted."
                    ),
                }
            else:
                message = {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tool_call],
                }
            return {"choices": [{"message": message}]}

        tool_messages = [message for message in messages if message["role"] == "tool"]
        results = [json.loads(message["content"]) for message in tool_messages]
        content = "; ".join(self._describe(result) for result in results)
        return {"choices": [{"message": {"role": "assistant", "content": content}}]}

    @staticmethod
    def _select_tool(query: str) -> dict | None:
        text = query.lower()
        if "downtime" in text:
            match = re.search(
                r"(\d+(?:\.\d+)?)\s*hours?\s*(?:at|@)\s*(?:₹\s*)?([\d,]+(?:\.\d+)?)",
                query,
                re.IGNORECASE,
            )
            if not match:
                return None
            name = "calculate_downtime"
            arguments = {
                "hours": float(match.group(1)),
                "cost_per_hour": float(match.group(2).replace(",", "")),
            }
        elif "repair" in text and "cost" in text:
            parts = re.search(r"([\d,]+(?:\.\d+)?)\s*parts", query, re.IGNORECASE)
            labor = re.search(
                r"([\d,]+(?:\.\d+)?)\s*(?:labor|labour)", query, re.IGNORECASE
            )
            if not parts or not labor:
                return None
            name = "estimate_repair_cost"
            arguments = {
                "parts_cost": float(parts.group(1).replace(",", "")),
                "labor_cost": float(labor.group(1).replace(",", "")),
            }
        elif "summar" in text:
            report_match = re.search(
                r"(?:maintenance\s+)?report\s*:\s*(.+)$",
                query,
                re.IGNORECASE | re.DOTALL,
            )
            if not report_match:
                return None
            name = "generate_summary"
            arguments = {"report_text": report_match.group(1).strip()}
        else:
            return None

        return {
            "id": "offline-demo-call",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)},
        }

    @staticmethod
    def _describe(result: dict) -> str:
        if result.get("status") != "success":
            return f"Tool result: {result.get('error', 'request was not accepted')}"
        values = result.get("result", {})
        if "total_cost" in values:
            return f"Calculated total: {values['total_cost']:.2f}"
        if "summary" in values:
            return f"Summary: {values['summary']}"
        return "Tool completed."


def create_app(
    database_path: str | Path | None = None,
    *,
    rate_limit: int = SUBMISSIONS_PER_WINDOW,
    rate_limit_window_seconds: int = RATE_LIMIT_WINDOW_SECONDS,
    max_stored_complaints: int = MAX_STORED_COMPLAINTS,
) -> FastAPI:
    if rate_limit < 1 or rate_limit_window_seconds < 1 or max_stored_complaints < 1:
        raise ValueError("rate limits and storage limit must be positive")
    configured_database = database_path or os.getenv("OPSFLO_DB_PATH")
    selected_database = Path(configured_database) if configured_database else DEFAULT_DATABASE
    app = FastAPI(
        title="OpsFlo Assessment Demo",
        description="Demo UI; Task 5 uses an offline mock and never calls a live LLM.",
    )
    app.add_middleware(RequestBodyLimitMiddleware, max_body_bytes=MAX_REQUEST_BODY_BYTES)
    rate_limiter = SubmissionRateLimiter(rate_limit, rate_limit_window_seconds)

    async def enforce_rate_limit(request: Request) -> None:
        client_key = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.check(client_key)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail="Submission rate limit reached. Try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    @app.exception_handler(RequestValidationError)
    async def invalid_request_handler(
        request: Request,
        error: RequestValidationError,
    ) -> JSONResponse:
        del request, error
        return JSONResponse(
            status_code=422,
            content={
                "status": "error",
                "error": "Request fields are invalid or exceed the allowed input limits.",
            },
        )

    @app.exception_handler(Exception)
    async def internal_error_handler(request: Request, error: Exception) -> JSONResponse:
        del request, error
        return JSONResponse(
            status_code=500,
            content={"status": "error", "error": "The demo could not process this request."},
        )

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(WEB_DIRECTORY / "index.html")

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "task5_mode": "offline_mock"}

    @app.post("/api/task1/complaints", dependencies=[Depends(enforce_rate_limit)])
    async def submit_complaint(body: ComplaintRequest) -> dict:
        try:
            result = process_complaint(body.complaint)
            MaintenanceDatabase(selected_database).insert(
                result,
                max_records=max_stored_complaints,
            )
        except ValueError:
            return JSONResponse(
                status_code=422,
                content={"status": "error", "error": "Complaint is invalid."},
            )
        except Exception:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "error": "Complaint could not be stored."},
            )
        return {
            "status": "success",
            **result.to_dict(),
        }

    @app.post("/api/task5/query", dependencies=[Depends(enforce_rate_limit)])
    async def run_offline_tool_demo(body: ToolQueryRequest) -> dict:
        try:
            result = run_tool_calling_query(OfflineMockProvider(), body.query)
        except Exception:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "error": "The offline tool demo failed."},
            )
        return {
            "mode": "offline_mock",
            "live_llm": False,
            **result,
        }

    return app


app = create_app()
