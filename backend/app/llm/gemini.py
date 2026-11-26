"""Google Gemini via the official `google-genai` SDK and its Interactions API.

Structured output: `response_format` with mime type application/json and a JSON
Schema, so the model must answer with JSON matching app.llm.prompt.RESPONSE_SCHEMA.
Docs: https://ai.google.dev/gemini-api/docs/structured-output (checked 2026-11-26).
"""

from google import genai
from google.genai import errors

# The Interactions API raises its own exception family, exported only from this module
# (google-genai 3.6). tests/test_gemini.py builds a real instance, so a rename breaks a test.
from google.genai._interactions_errors import GeminiNextGenAPIClientError

from app.config import Settings
from app.llm.base import LlmProviderError, LlmResponse, Prompt

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "",
        thinking_level: str = "",
        client: genai.Client | None = None,
    ):
        if not api_key and client is None:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER=gemini")
        self.model = model or DEFAULT_MODEL
        self.thinking_level = thinking_level
        self._client = client or genai.Client(api_key=api_key)

    async def generate(self, prompt: Prompt) -> LlmResponse:
        try:
            interaction = await self._client.aio.interactions.create(
                model=self.model,
                # Docs list the supported levels per model; an unsupported one is a 400 error.
                **(
                    {"generation_config": {"thinking_level": self.thinking_level}}
                    if self.thinking_level
                    else {}
                ),
                system_instruction=prompt.system,
                input=prompt.user_message,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": prompt.response_schema,
                },
            )
        except (GeminiNextGenAPIClientError, errors.APIError) as exc:
            # Only the class and status code: the error body can echo parts of the request.
            status = getattr(exc, "status_code", None) or getattr(exc, "code", None) or "-"
            raise LlmProviderError(f"Gemini API error {type(exc).__name__}, HTTP {status}") from None

        usage = interaction.usage
        input_tokens = (usage.total_input_tokens or 0) if usage else 0
        # Thinking tokens are billed as output tokens.
        output_tokens = ((usage.total_output_tokens or 0) + (usage.total_thought_tokens or 0)) if usage else 0
        return LlmResponse(interaction.output_text or "", input_tokens, output_tokens)


def create_provider(settings: Settings) -> GeminiProvider:
    return GeminiProvider(
        settings.llm_api_key.get_secret_value(), settings.llm_model, settings.llm_thinking_level.strip()
    )
