"""Provider-agnostic interface for LLMs.

A provider is a module in `app/llm/` exposing `create_provider(settings)`.
`LLM_PROVIDER=gemini` loads `app/llm/gemini.py`, so adding a provider
(OpenAI, Claude, ...) means adding one file.
"""

import importlib
import json
import re
from dataclasses import dataclass
from typing import Any, Protocol

from app.config import Settings


@dataclass(frozen=True)
class Prompt:
    system: str
    data: dict[str, Any]  # sent to the model as JSON, never pasted into a sentence
    response_schema: dict[str, Any]  # JSON Schema the answer must follow

    @property
    def user_message(self) -> str:
        return json.dumps(self.data, ensure_ascii=False)


@dataclass(frozen=True)
class LlmResponse:
    text: str  # raw JSON text, validated later by app.processing
    input_tokens: int
    output_tokens: int


class LlmProviderError(Exception):
    """The provider failed (network, auth, quota...). The message must not contain secrets."""


class LlmProvider(Protocol):
    name: str
    model: str

    async def generate(self, prompt: Prompt) -> LlmResponse: ...


_PROVIDER_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


def load_provider(settings: Settings) -> LlmProvider:
    name = settings.llm_provider.strip().lower()
    if not _PROVIDER_NAME.match(name) or name == "base":
        raise ValueError(f"Invalid LLM_PROVIDER: {settings.llm_provider!r}")
    try:
        module = importlib.import_module(f"app.llm.{name}")
    except ModuleNotFoundError as exc:
        if exc.name == f"app.llm.{name}":
            raise ValueError(f"Unknown LLM_PROVIDER: {name!r}") from exc
        raise
    return module.create_provider(settings)
