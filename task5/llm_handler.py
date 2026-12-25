import json
import os
import urllib.request
from typing import Protocol

from .schemas import TOOL_DEFINITIONS


class ChatProvider(Protocol):
    def chat(self, messages: list[dict], tools: list[dict] | None) -> dict:
        """Return an OpenAI-compatible chat completion response."""


class OpenAICompatibleProvider:
    def __init__(self) -> None:
        self.api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.base_url = (
            os.getenv("LLM_BASE_URL")
            or os.getenv("OPENAI_BASE_URL")
            or "https://api.openai.com/v1"
        ).rstrip("/")
        self.model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        if not self.api_key:
            raise RuntimeError(
                "Set LLM_API_KEY (or OPENAI_API_KEY) before using the live LLM provider"
            )

    def chat(self, messages: list[dict], tools: list[dict] | None) -> dict:
        payload: dict = {"model": self.model, "messages": messages}
        if tools is not None:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LLM HTTP {error.code}: {body}") from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"LLM connection failed: {error.reason}") from error
