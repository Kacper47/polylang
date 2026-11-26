"""The Gemini provider with a fake SDK client: no network, no API key."""

from types import SimpleNamespace

import httpx
import pytest
from google.genai import errors

from app.config import Settings
from app.llm.base import LlmProviderError, load_provider
from app.llm.gemini import DEFAULT_MODEL, GeminiProvider
from app.llm.prompt import build_prompt
from app.schemas import GenerateRequest

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeInteractions:
    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.result


def fake_client(interactions):
    return SimpleNamespace(aio=SimpleNamespace(interactions=interactions))


PROMPT = build_prompt(
    GenerateRequest(learn_language="ru", translation_language="pl", context="kawiarnia"), count=5
)


async def test_request_uses_structured_output_and_system_instruction():
    usage = SimpleNamespace(total_input_tokens=120, total_output_tokens=80, total_thought_tokens=15)
    interactions = FakeInteractions(SimpleNamespace(output_text='{"items": []}', usage=usage))
    provider = GeminiProvider("key", client=fake_client(interactions))

    response = await provider.generate(PROMPT)

    call = interactions.calls[0]
    assert call["model"] == DEFAULT_MODEL
    assert call["system_instruction"] == PROMPT.system
    assert call["input"] == PROMPT.user_message
    assert call["response_format"] == {
        "type": "text",
        "mime_type": "application/json",
        "schema": PROMPT.response_schema,
    }
    assert (response.text, response.input_tokens, response.output_tokens) == ('{"items": []}', 120, 95)
    assert "generation_config" not in call  # no thinking level configured: model default


async def test_thinking_level_is_sent_when_configured():
    interactions = FakeInteractions(SimpleNamespace(output_text="{}", usage=None))
    provider = GeminiProvider("key", thinking_level="medium", client=fake_client(interactions))
    await provider.generate(PROMPT)
    assert interactions.calls[0]["generation_config"] == {"thinking_level": "medium"}


async def test_missing_usage_and_text_do_not_crash():
    provider = GeminiProvider(
        "key", client=fake_client(FakeInteractions(SimpleNamespace(output_text=None, usage=None)))
    )
    response = await provider.generate(PROMPT)
    assert (response.text, response.input_tokens, response.output_tokens) == ("", 0, 0)


def interactions_error(status: int):
    from google.genai._interactions_errors import APIStatusError

    request = httpx.Request("POST", "https://example.invalid")
    response = httpx.Response(status, request=request, json={"error": {"message": "key sk-123 echoed"}})
    return APIStatusError("key sk-123 echoed", response=response, body=None)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (interactions_error(429), "Gemini API error APIStatusError, HTTP 429"),
        (
            errors.ClientError(403, {"error": {"message": "key sk-123 echoed"}}),
            "Gemini API error ClientError, HTTP 403",
        ),
    ],
)
async def test_api_errors_become_provider_errors_without_details(error, expected):
    provider = GeminiProvider("key", client=fake_client(FakeInteractions(error=error)))
    with pytest.raises(LlmProviderError) as exc_info:
        await provider.generate(PROMPT)
    assert str(exc_info.value) == expected
    assert "sk-123" not in str(exc_info.value)


async def test_network_error_becomes_provider_error():
    # The SDK wraps transport failures in its own exception.
    from google.genai._interactions_errors import APIConnectionError

    error = APIConnectionError(request=httpx.Request("POST", "https://example.invalid"))
    provider = GeminiProvider("key", client=fake_client(FakeInteractions(error=error)))
    with pytest.raises(LlmProviderError, match="APIConnectionError"):
        await provider.generate(PROMPT)


def test_loaded_by_name_with_configured_model():
    provider = load_provider(Settings(llm_provider="gemini", llm_api_key="k", llm_model="gemini-x"))
    assert (provider.name, provider.model, provider.thinking_level) == ("gemini", "gemini-x", "medium")


def test_requires_api_key():
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        load_provider(Settings(llm_provider="gemini", llm_api_key=""))


@pytest.mark.parametrize("name", ["openai", "../etc", "base", "Gemini; rm"])
def test_unknown_or_unsafe_provider_names(name):
    with pytest.raises(ValueError):
        load_provider(Settings(llm_provider=name))
