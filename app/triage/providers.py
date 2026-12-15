"""Text providers: the component that turns a prompt into raw text (LR4 sections 3-4).

A provider only sees the prompt it is given: it cannot read files, run SQL or change issues.
"""

import json
import os
import socket
import urllib.error
import urllib.request
from collections import deque
from typing import Protocol

LLM_TIMEOUT_S = 8


class ProviderUnavailable(Exception):
    """The model service cannot be reached (-> error_code=unavailable)."""


class TextProvider(Protocol):
    source: str

    def generate(self, prompt: str) -> str: ...


class MockLLM:
    """Test double: a queue of scripted answers or exceptions; records every prompt."""

    source = "mock"

    def __init__(self, *responses):
        self.responses = deque(responses)
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.responses:
            raise AssertionError("Незапланований виклик провайдера")
        response = self.responses.popleft()
        if isinstance(response, Exception):
            raise response
        return response


class OllamaProvider:
    """Optional real model via a local Ollama /api/generate (stream=false), 8 s per call, no retries."""

    source = "llm"

    def __init__(self, model: str, url: str = "http://127.0.0.1:11434", schema: dict | None = None):
        self.model = model
        self.url = url.rstrip("/") + "/api/generate"
        self.schema = schema

    def generate(self, prompt: str) -> str:
        body = {"model": self.model, "prompt": prompt, "stream": False, "options": {"temperature": 0}}
        if self.schema is not None:
            body["format"] = self.schema
        request = urllib.request.Request(
            self.url, data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=LLM_TIMEOUT_S) as response:  # nosec B310
                payload = json.loads(response.read().decode("utf-8"))
        except (TimeoutError, socket.timeout) as exc:
            raise TimeoutError("LLM timeout") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise TimeoutError("LLM timeout") from exc
            raise ProviderUnavailable(str(exc.reason)) from exc
        except (ConnectionError, json.JSONDecodeError) as exc:
            raise ProviderUnavailable(str(exc)) from exc
        text = payload.get("response")
        if not isinstance(text, str):
            raise ProviderUnavailable("no text in the model answer")
        return text


def provider_from_env():
    """MIT_PROVIDER: disabled (default) | llm. The mock is passed to create_app() by tests and demos."""
    name = os.environ.get("MIT_PROVIDER", "disabled")
    if name == "disabled":
        return None
    if name == "llm":
        return OllamaProvider(
            model=os.environ.get("MIT_LLM_MODEL", "qwen2.5:3b"),
            url=os.environ.get("MIT_LLM_URL", "http://127.0.0.1:11434"),
        )
    raise ValueError(f"MIT_PROVIDER must be 'disabled' or 'llm', got {name!r}")
