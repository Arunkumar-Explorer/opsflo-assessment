import math


TOOL_SCHEMAS = {
    "calculate_downtime": {
        "type": "object",
        "properties": {
            "hours": {"type": "number", "minimum": 0, "maximum": 8760},
            "cost_per_hour": {"type": "number", "minimum": 0, "maximum": 100000000},
        },
        "required": ["hours", "cost_per_hour"],
        "additionalProperties": False,
    },
    "estimate_repair_cost": {
        "type": "object",
        "properties": {
            "parts_cost": {"type": "number", "minimum": 0, "maximum": 100000000},
            "labor_cost": {"type": "number", "minimum": 0, "maximum": 100000000},
        },
        "required": ["parts_cost", "labor_cost"],
        "additionalProperties": False,
    },
    "generate_summary": {
        "type": "object",
        "properties": {
            "report_text": {"type": "string", "minLength": 1, "maxLength": 5000},
        },
        "required": ["report_text"],
        "additionalProperties": False,
    },
}


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "calculate_downtime",
            "description": "Calculate total equipment downtime cost.",
            "parameters": TOOL_SCHEMAS["calculate_downtime"],
        },
    },
    {
        "type": "function",
        "function": {
            "name": "estimate_repair_cost",
            "description": "Estimate the total repair expense from parts and labor costs.",
            "parameters": TOOL_SCHEMAS["estimate_repair_cost"],
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_summary",
            "description": "Summarize a maintenance report.",
            "parameters": TOOL_SCHEMAS["generate_summary"],
        },
    },
]


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_arguments(tool_name: str, arguments: object) -> dict:
    if tool_name not in TOOL_SCHEMAS:
        raise ValueError(f"unknown tool: {tool_name}")
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be a JSON object")

    schema = TOOL_SCHEMAS[tool_name]
    properties = schema["properties"]
    required = schema["required"]

    extra = set(arguments) - set(properties)
    if extra:
        raise ValueError(f"unexpected argument(s): {', '.join(sorted(extra))}")

    missing = [name for name in required if name not in arguments]
    if missing:
        raise ValueError(f"missing required argument(s): {', '.join(missing)}")

    validated = {}
    for name, value in arguments.items():
        rule = properties[name]
        if rule["type"] == "number":
            if not is_number(value):
                raise ValueError(f"{name} must be a number")
            if value < rule["minimum"] or value > rule["maximum"]:
                raise ValueError(
                    f"{name} must be between {rule['minimum']} and {rule['maximum']}"
                )
            validated[name] = float(value)
        elif rule["type"] == "string":
            if not isinstance(value, str):
                raise ValueError(f"{name} must be a string")
            if len(value) < rule["minLength"] or len(value) > rule["maxLength"]:
                raise ValueError(
                    f"{name} length must be between {rule['minLength']} and {rule['maxLength']}"
                )
            validated[name] = value.strip()
            if not validated[name]:
                raise ValueError(f"{name} must not be empty")
    return validated
