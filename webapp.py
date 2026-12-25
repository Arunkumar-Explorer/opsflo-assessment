"""Clearly labeled demo web application; Task 5 is offline-only here."""

import json
import os
import re
import tempfile
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from task1.classifier import process_complaint
from task1.database import MaintenanceDatabase
from task5.main import run_tool_calling_query


MAX_COMPLAINT_LENGTH = 1500
MAX_QUERY_LENGTH = 2000
DEFAULT_DATABASE = Path(tempfile.gettempdir()) / "opsflo-demo" / "maintenance.db"
WEB_DIRECTORY = Path(__file__).resolve().parent / "web"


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


def create_app(database_path: str | Path | None = None) -> FastAPI:
    configured_database = database_path or os.getenv("OPSFLO_DB_PATH")
    selected_database = Path(configured_database) if configured_database else DEFAULT_DATABASE
    app = FastAPI(
        title="OpsFlo Assessment Demo",
        description="Demo UI; Task 5 uses an offline mock and never calls a live LLM.",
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

    @app.post("/api/task1/complaints")
    async def submit_complaint(body: ComplaintRequest) -> dict:
        try:
            result = process_complaint(body.complaint)
            MaintenanceDatabase(selected_database).insert(result)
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

    @app.post("/api/task5/query")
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
