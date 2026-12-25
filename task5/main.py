import argparse
import json
import urllib.error
from pathlib import Path

from .llm_handler import OpenAICompatibleProvider
from .executor import execute_tool
from .logger import ExecutionLogger
from .schemas import TOOL_DEFINITIONS


DEFAULT_LOG = Path(__file__).resolve().parent / "logs" / "execution_logs.jsonl"


def run_tool_calling_query(provider, user_query: str) -> dict:
    messages = [
        {
            "role": "system",
            "content": (
                "You are an OpsFlo maintenance operations assistant. "
                "Use the provided tools only when the user's request requires their calculation or summary. "
                "Never invent values; if required values are missing, ask a concise clarification instead "
                "of calling a tool. Return a concise final response."
            ),
        },
        {"role": "user", "content": user_query},
    ]
    first = provider.chat(messages, TOOL_DEFINITIONS)
    choice = first["choices"][0]
    message = choice["message"]

    tool_calls = message.get("tool_calls") or []
    if not tool_calls:
        content = message.get("content") or ""
        return {
            "user_query": user_query,
            "selected_tool": None,
            "arguments": None,
            "status": "no_tool",
            "final_result": {"answer": content},
        }

    messages.append(message)
    executions = []
    parsed_arguments = []
    validation_errors = []
    for call in tool_calls:
        function = call.get("function", {})
        tool_name = function.get("name", "")
        raw_arguments = function.get("arguments", "{}")
        try:
            if isinstance(raw_arguments, str):
                arguments = json.loads(raw_arguments)
            elif isinstance(raw_arguments, dict):
                arguments = raw_arguments
            else:
                raise ValueError("tool arguments must be a JSON object")
        except (json.JSONDecodeError, ValueError) as error:
            arguments = None
            message = (
                f"arguments are not valid JSON: {error.msg}"
                if isinstance(error, json.JSONDecodeError)
                else str(error)
            )
            execution = {
                "tool_name": tool_name,
                "status": "error",
                "error": message,
            }
            validation_errors.append(execution["error"])
        else:
            execution = execute_tool(tool_name, arguments)
            if execution["status"] == "error":
                validation_errors.append(execution["error"])

        executions.append(execution)
        parsed_arguments.append(arguments)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": call.get("id", ""),
                "content": json.dumps(execution, ensure_ascii=False),
            }
        )

    final = provider.chat(messages, None)
    final_message = final["choices"][0]["message"]
    final_content = final_message.get("content") or ""

    if len(executions) == 1:
        execution = executions[0]
        result = execution
        selected_tool = execution["tool_name"]
        arguments = parsed_arguments[0]
    else:
        result = executions
        selected_tool = [execution["tool_name"] for execution in executions]
        arguments = parsed_arguments

    return {
        "user_query": user_query,
        "selected_tool": selected_tool,
        "arguments": arguments,
        "status": "success" if all(e["status"] == "success" for e in executions) else "error",
        "final_result": result,
        "llm_response": final_content,
        "validation_error": "; ".join(validation_errors) if validation_errors else None,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OpsFlo Structured Tool Calling")
    parser.add_argument("query", nargs="?", help="Request for a tool or an unrelated question")
    parser.add_argument(
        "--log",
        default=str(DEFAULT_LOG),
        help="JSON Lines execution log path",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    query = args.query
    if query is None:
        query = input("Enter request: ").strip()
    if not query:
        print(json.dumps({"status": "error", "error": "query must not be empty"}, indent=2))
        return 2

    try:
        provider = OpenAICompatibleProvider()
        output = run_tool_calling_query(provider, query)
    except (RuntimeError, KeyError, IndexError, urllib.error.URLError) as error:
        print(json.dumps({"status": "error", "error": str(error)}, indent=2))
        return 1

    ExecutionLogger(args.log).log(
        user_query=output["user_query"],
        selected_tool=output["selected_tool"],
        arguments=output["arguments"],
        status=output["status"],
        final_result=output["final_result"],
        validation_error=output.get("validation_error"),
    )
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
