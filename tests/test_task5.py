import tempfile
import unittest
from pathlib import Path

from task5.executor import execute_tool
from task5.functions import calculate_downtime, estimate_repair_cost, generate_summary
from task5.logger import ExecutionLogger
from task5.main import run_tool_calling_query
from task5.schemas import validate_arguments


class MockProvider:
    def __init__(self, first_response: dict) -> None:
        self.first_response = first_response
        self.calls = []

    def chat(self, messages: list[dict], tools: list[dict] | None) -> dict:
        self.calls.append((messages, tools))
        if len(self.calls) == 1:
            return self.first_response
        return {
            "choices": [
                {"message": {"role": "assistant", "content": "The tool completed successfully."}}
            ]
        }


class Task5Tests(unittest.TestCase):
    def test_three_functions(self) -> None:
        self.assertEqual(calculate_downtime(5, 2000), {"total_cost": 10000})
        self.assertEqual(estimate_repair_cost(5000, 3000), {"total_cost": 8000})
        summary = generate_summary(
            "The motor stopped. The bearing is damaged. Production is paused."
        )
        self.assertIn("The motor stopped.", summary["summary"])

    def test_summary_stays_within_limit_for_unbroken_text(self) -> None:
        summary = generate_summary("A" * 5000)["summary"]
        self.assertLessEqual(len(summary), 280)
        self.assertTrue(summary.endswith("..."))

    def test_strict_number_validation(self) -> None:
        self.assertEqual(
            validate_arguments("calculate_downtime", {"hours": 5, "cost_per_hour": 2000}),
            {"hours": 5.0, "cost_per_hour": 2000.0},
        )
        with self.assertRaises(ValueError):
            validate_arguments("calculate_downtime", {"hours": "five", "cost_per_hour": 2000})
        with self.assertRaises(ValueError):
            validate_arguments("calculate_downtime", {"hours": -1, "cost_per_hour": 2000})
        with self.assertRaises(ValueError):
            validate_arguments(
                "calculate_downtime",
                {"hours": 5, "cost_per_hour": 2000, "extra": True},
            )
        with self.assertRaises(ValueError):
            validate_arguments("calculate_downtime", {"hours": 5})
        with self.assertRaises(ValueError):
            validate_arguments("calculate_downtime", {"hours": True, "cost_per_hour": 2000})

    def test_executor_rejects_before_execution(self) -> None:
        result = execute_tool("calculate_downtime", {"hours": -5, "cost_per_hour": 2000})
        self.assertEqual(result["status"], "error")
        unknown = execute_tool("delete_database", {})
        self.assertEqual(unknown["status"], "error")

    def test_mock_tool_call_cycle(self) -> None:
        provider = MockProvider(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call-1",
                                    "type": "function",
                                    "function": {
                                        "name": "calculate_downtime",
                                        "arguments": '{"hours": 5, "cost_per_hour": 2000}',
                                    },
                                }
                            ],
                        }
                    }
                ]
            }
        )
        output = run_tool_calling_query(
            provider, "Calculate downtime for 5 hours at 2000 per hour"
        )
        self.assertEqual(output["selected_tool"], "calculate_downtime")
        self.assertEqual(output["final_result"]["result"]["total_cost"], 10000)
        self.assertEqual(output["status"], "success")
        self.assertEqual(len(provider.calls), 2)

    def test_mock_summary_tool_call_cycle(self) -> None:
        provider = MockProvider(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call-summary",
                                    "type": "function",
                                    "function": {
                                        "name": "generate_summary",
                                        "arguments": (
                                            '{"report_text": "The motor stopped. '
                                            'The bearing is damaged."}'
                                        ),
                                    },
                                }
                            ],
                        }
                    }
                ]
            }
        )
        output = run_tool_calling_query(
            provider,
            "Summarize this maintenance report: The motor stopped. The bearing is damaged.",
        )
        self.assertEqual(output["status"], "success")
        self.assertEqual(output["selected_tool"], "generate_summary")
        self.assertEqual(
            output["final_result"]["result"]["summary"],
            "The motor stopped. The bearing is damaged.",
        )
        self.assertEqual(len(provider.calls), 2)

    def test_mock_no_tool_request(self) -> None:
        provider = MockProvider(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "There is no relevant tool for that question.",
                        }
                    }
                ]
            }
        )
        output = run_tool_calling_query(provider, "What is preventive maintenance?")
        self.assertIsNone(output["selected_tool"])
        self.assertEqual(output["status"], "no_tool")
        self.assertEqual(len(provider.calls), 1)

    def test_malformed_tool_json_is_structured_error(self) -> None:
        provider = MockProvider(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call-bad",
                                    "type": "function",
                                    "function": {
                                        "name": "calculate_downtime",
                                        "arguments": "{not valid json",
                                    },
                                }
                            ],
                        }
                    }
                ]
            }
        )
        output = run_tool_calling_query(provider, "Calculate downtime")
        self.assertEqual(output["status"], "error")
        self.assertIsNone(output["arguments"])
        self.assertIn("arguments are not valid JSON", output["validation_error"])
        self.assertEqual(output["final_result"]["status"], "error")
        self.assertEqual(len(provider.calls), 2)

    def test_multiple_tool_calls_are_supported(self) -> None:
        provider = MockProvider(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call-1",
                                    "type": "function",
                                    "function": {
                                        "name": "calculate_downtime",
                                        "arguments": '{"hours": 5, "cost_per_hour": 2000}',
                                    },
                                },
                                {
                                    "id": "call-2",
                                    "type": "function",
                                    "function": {
                                        "name": "estimate_repair_cost",
                                        "arguments": '{"parts_cost": 5000, "labor_cost": 3000}',
                                    },
                                },
                            ],
                        }
                    }
                ]
            }
        )
        output = run_tool_calling_query(
            provider,
            "Calculate downtime and estimate repair cost",
        )
        self.assertEqual(output["status"], "success")
        self.assertEqual(
            output["selected_tool"],
            ["calculate_downtime", "estimate_repair_cost"],
        )
        self.assertEqual(len(output["arguments"]), 2)
        self.assertEqual(output["final_result"][0]["result"]["total_cost"], 10000)
        self.assertEqual(output["final_result"][1]["result"]["total_cost"], 8000)

    def test_error_is_written_to_json_lines_log(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "execution.jsonl"
            ExecutionLogger(log_path).log(
                "Calculate downtime",
                "calculate_downtime",
                None,
                "error",
                {"status": "error", "error": "arguments are not valid JSON"},
                "arguments are not valid JSON",
            )
            text = log_path.read_text(encoding="utf-8")
            self.assertIn('"status": "error"', text)
            self.assertIn('"validation_error": "arguments are not valid JSON"', text)

    def test_json_lines_logger(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / "logs" / "execution.jsonl"
            ExecutionLogger(log_path).log(
                "Calculate 5 hours at 2000",
                "calculate_downtime",
                {"hours": 5, "cost_per_hour": 2000},
                "success",
                {"tool_name": "calculate_downtime", "status": "success", "result": {"total_cost": 10000}},
            )
            text = log_path.read_text(encoding="utf-8")
            self.assertIn('"selected_tool": "calculate_downtime"', text)
            self.assertIn('"timestamp"', text)


if __name__ == "__main__":
    unittest.main()
