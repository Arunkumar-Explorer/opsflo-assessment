import json
from datetime import datetime, timezone
from pathlib import Path


class ExecutionLogger:
    def __init__(self, log_path: str | Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        user_query: str,
        selected_tool: str | None,
        arguments: object,
        status: str,
        final_result: object,
        validation_error: str | None = None,
    ) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_query": user_query,
            "selected_tool": selected_tool,
            "arguments": arguments,
            "status": status,
            "final_result": final_result,
        }
        if validation_error:
            record["validation_error"] = validation_error
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
