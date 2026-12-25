import asyncio
import logging
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from task1.database import MaintenanceDatabase
from webapp import (
    MAX_COMPLAINT_LENGTH,
    MAX_QUERY_LENGTH,
    MAX_REQUEST_BODY_BYTES,
    RequestBodyLimitMiddleware,
    create_app,
)


class DemoWebAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory(prefix="opsflo-web-test-")
        database_path = Path(self.temporary_directory.name) / "demo.db"
        self.client = TestClient(create_app(database_path))

    def tearDown(self) -> None:
        self.client.close()
        self.temporary_directory.cleanup()

    def test_home_and_health_explicitly_label_demo(self) -> None:
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("offline mock", home.text.lower())
        self.assertIn("offline mock · no live llm", home.text.lower())
        self.assertIn("ephemeral sqlite", home.text.lower())
        self.assertIn("sample, non-sensitive data", home.text.lower())
        self.assertIn("10 submissions/minute", home.text.lower())
        self.assertIn("up to 500 task 1 records", home.text.lower())
        self.assertIn('aria-live="polite"', home.text.lower())
        self.assertNotIn("https://", home.text.lower())

        health = self.client.get("/health")
        self.assertEqual(health.json()["task5_mode"], "offline_mock")

    def test_task1_returns_only_submitting_users_result(self) -> None:
        first = self.client.post(
            "/api/task1/complaints",
            json={"complaint": "Motor wiring is damaged"},
        )
        second = self.client.post(
            "/api/task1/complaints",
            json={"complaint": "Temperature sensor is not responding"},
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["category"], "Electrical")
        self.assertEqual(first.json()["priority"], "High")
        self.assertNotIn("id", first.json())
        self.assertNotIn("Temperature sensor", json.dumps(first.json()))
        self.assertEqual(second.json()["category"], "Sensor")
        self.assertEqual(self.client.get("/api/task1/complaints").status_code, 405)

    def test_task1_rejects_oversized_input_without_echo(self) -> None:
        oversized = "x" * (MAX_COMPLAINT_LENGTH + 1)
        response = self.client.post(
            "/api/task1/complaints",
            json={"complaint": oversized},
        )
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("x" * 50, response.text)

    def test_request_body_byte_limit(self) -> None:
        response = self.client.post(
            "/api/task5/query",
            content=b"x" * (MAX_REQUEST_BODY_BYTES + 1),
            headers={"content-type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)
        self.assertNotIn("x" * 50, response.text)

    def test_submission_rate_limit(self) -> None:
        limited_client = TestClient(
            create_app(
                Path(self.temporary_directory.name) / "rate-limited.db",
                rate_limit=2,
                rate_limit_window_seconds=60,
            )
        )
        try:
            for complaint in ("first", "second"):
                response = limited_client.post(
                    "/api/task1/complaints",
                    json={"complaint": complaint},
                )
                self.assertEqual(response.status_code, 200)

            rejected = limited_client.post(
                "/api/task5/query",
                json={"query": "What is preventive maintenance?"},
            )
            self.assertEqual(rejected.status_code, 429)
            self.assertGreaterEqual(int(rejected.headers["retry-after"]), 1)
        finally:
            limited_client.close()

    def test_task1_storage_is_capped(self) -> None:
        database_path = Path(self.temporary_directory.name) / "capped.db"
        capped_client = TestClient(
            create_app(database_path, max_stored_complaints=2)
        )
        try:
            for complaint in ("first complaint", "second complaint", "third complaint"):
                response = capped_client.post(
                    "/api/task1/complaints",
                    json={"complaint": complaint},
                )
                self.assertEqual(response.status_code, 200)
        finally:
            capped_client.close()

        stored = MaintenanceDatabase(database_path).list_records()
        self.assertEqual(len(stored), 2)
        self.assertEqual(
            {record["complaint"] for record in stored},
            {"second complaint", "third complaint"},
        )

    def test_task5_uses_existing_flow_with_offline_mock(self) -> None:
        response = self.client.post(
            "/api/task5/query",
            json={"query": "Calculate downtime for 5 hours at 2000 per hour"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["mode"], "offline_mock")
        self.assertFalse(body["live_llm"])
        self.assertEqual(body["selected_tool"], "calculate_downtime")
        self.assertEqual(body["final_result"]["result"]["total_cost"], 10000)

    def test_task5_no_tool_and_oversized_request(self) -> None:
        no_tool = self.client.post(
            "/api/task5/query",
            json={"query": "What is preventive maintenance?"},
        )
        self.assertEqual(no_tool.status_code, 200)
        self.assertEqual(no_tool.json()["status"], "no_tool")
        self.assertIsNone(no_tool.json()["selected_tool"])

        oversized = self.client.post(
            "/api/task5/query",
            json={"query": "x" * (MAX_QUERY_LENGTH + 1)},
        )
        self.assertEqual(oversized.status_code, 422)
        self.assertNotIn("x" * 50, oversized.text)

    def test_request_content_is_not_logged(self) -> None:
        sentinel = "PRIVATE-COMPLAINT-DO-NOT-LOG"
        with self.assertLogs(level=logging.INFO) as captured:
            response = self.client.post(
                "/api/task1/complaints",
                json={"complaint": sentinel},
            )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(sentinel, "\n".join(captured.output))


class RequestBodyLimitMiddlewareTests(unittest.TestCase):
    def test_streaming_body_without_content_length_is_limited(self) -> None:
        called = False
        responses = []
        chunks = [
            {"type": "http.request", "body": b"123456", "more_body": True},
            {"type": "http.request", "body": b"78901", "more_body": False},
        ]

        async def app(scope, receive, send):
            nonlocal called
            called = True

        async def receive():
            return chunks.pop(0)

        async def send(message):
            responses.append(message)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/task1/complaints",
            "headers": [],
        }
        middleware = RequestBodyLimitMiddleware(app, max_body_bytes=10)
        asyncio.run(middleware(scope, receive, send))

        self.assertFalse(called)
        self.assertEqual(responses[0]["status"], 413)


if __name__ == "__main__":
    unittest.main()
