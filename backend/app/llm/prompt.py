"""Prompt for vocabulary generation.

The instruction is in English: the app is language-neutral and models follow
English instructions most reliably. User input is passed as JSON data,
never formatted into the instruction, which limits prompt injection.
"""

from pathlib import Path

from app.languages import get_language
from app.llm.base import Prompt
from app.schemas import GenerateRequest, Kind

SYSTEM_INSTRUCTION = (Path(__file__).parent / "system_prompt.md").read_text(encoding="utf-8")

_KIND = {Kind.WORDS: "words", Kind.PHRASES: "phrases"}

# Written by hand rather than LlmOutput.model_json_schema(): providers handle a plain
# nullable type ["string", "null"] better than Pydantic's anyOf/title output.
# tests/test_prompt.py checks that it matches the LlmOutput model.
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "term": {"type": "string"},
                    "translation": {"type": "string"},
                    "transliteration": {"type": ["string", "null"]},
                },
                "required": ["term", "translation", "transliteration"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


def build_prompt(request: GenerateRequest, count: int, exclude: list[str] | None = None) -> Prompt:
    learn = get_language(request.learn_language)
    target = get_language(request.translation_language)
    data = {
        "learning_language": learn.name,
        "learning_variant": learn.variant,
        "translation_language": target.name,
        "translation_variant": target.variant,
        "transliterate": learn.needs_transliteration,
        "context": request.context,
        "type": _KIND[request.kind],
        "count": count,
        "exclude": exclude or [],
    }
    return Prompt(system=SYSTEM_INSTRUCTION, data=data, response_schema=RESPONSE_SCHEMA)
