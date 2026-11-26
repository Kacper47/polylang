"""Offline provider: real restaurant vocabulary from a fixed file, no API key needed.

Ignores the context and the word/phrase type (the UI shows a demo-mode notice),
but respects the language pair, count and `exclude`, and returns
JSON exactly like a real model, so the whole pipeline is exercised.
"""

import asyncio
import json
from pathlib import Path

from app.config import Settings
from app.languages import LANGUAGES, Language
from app.llm.base import LlmResponse, Prompt

_DATA = json.loads((Path(__file__).parent / "mock_data.json").read_text(encoding="utf-8"))


def _find_language(name: str, variant: str | None) -> Language:
    return next(lang for lang in LANGUAGES.values() if (lang.name, lang.variant) == (name, variant))


class MockProvider:
    name = "mock"

    def __init__(self, model: str = "", delay_seconds: float = 0.0):
        self.model = model or "mock-restaurant-v1"
        self.delay_seconds = delay_seconds

    async def generate(self, prompt: Prompt) -> LlmResponse:
        data = prompt.data
        learn = _find_language(data["learning_language"], data["learning_variant"])
        target = _find_language(data["translation_language"], data["translation_variant"])
        excluded = {term.casefold() for term in data["exclude"]}

        concepts = [c for c in _DATA["concepts"] if c["terms"][learn.code].casefold() not in excluded]

        items = [
            {
                "term": c["terms"][learn.code],
                "translation": c["terms"][target.code],
                "transliteration": c["transliterations"].get(learn.code),
            }
            for c in concepts[: data["count"]]
        ]
        text = json.dumps({"items": items}, ensure_ascii=False)
        if self.delay_seconds:
            await asyncio.sleep(self.delay_seconds)  # lets the UI show its loading state
        # Rough token estimate (~4 characters per token) so cost logging has numbers.
        return LlmResponse(text, len(prompt.system + prompt.user_message) // 4, len(text) // 4)


def create_provider(settings: Settings) -> MockProvider:
    return MockProvider(settings.llm_model, settings.llm_mock_delay_seconds)
