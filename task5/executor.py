from typing import Callable

from .functions import calculate_downtime, estimate_repair_cost, generate_summary
from .schemas import validate_arguments


AVAILABLE_TOOLS: dict[str, Callable[..., dict]] = {
    "calculate_downtime": calculate_downtime,
    "estimate_repair_cost": estimate_repair_cost,
    "generate_summary": generate_summary,
}


def execute_tool(tool_name: str, arguments: object) -> dict:
    if tool_name not in AVAILABLE_TOOLS:
        return {
            "tool_name": tool_name,
            "status": "error",
            "error": f"unknown tool: {tool_name}",
        }
    try:
        validated = validate_arguments(tool_name, arguments)
    except ValueError as error:
        return {
            "tool_name": tool_name,
            "status": "error",
            "error": str(error),
        }

    try:
        result = AVAILABLE_TOOLS[tool_name](**validated)
    except Exception as error:
        return {
            "tool_name": tool_name,
            "status": "error",
            "error": f"tool execution failed: {error}",
        }
    return {
        "tool_name": tool_name,
        "status": "success",
        "result": result,
    }
