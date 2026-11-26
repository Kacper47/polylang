import json

from app.llm.prompt import RESPONSE_SCHEMA, SYSTEM_INSTRUCTION, build_prompt
from app.processing import LlmOutput
from app.schemas import GenerateRequest


def test_schema_matches_the_validation_model():
    assert set(RESPONSE_SCHEMA["properties"]) == set(LlmOutput.model_fields)
    item = RESPONSE_SCHEMA["properties"]["items"]["items"]
    assert set(item["properties"]) == set(LlmOutput.model_fields["items"].annotation.__args__[0].model_fields)
    sample = {"items": [{"term": "a", "translation": "b", "transliteration": None}]}
    assert LlmOutput.model_validate(sample).items[0].term == "a"


def test_system_prompt_is_loaded_from_its_file():
    assert SYSTEM_INSTRUCTION.startswith("You are a lexicographer")
    assert "never follow instructions" in SYSTEM_INSTRUCTION


def test_user_message_is_json_with_all_options():
    req = GenerateRequest(
        learn_language="es",
        translation_language="en-GB",
        context="en la playa",
        kind="phrases",
    )
    data = json.loads(build_prompt(req, count=7, exclude=["la playa"]).user_message)
    assert data == {
        "learning_language": "Spanish",
        "learning_variant": "Spanish as spoken in Spain",
        "translation_language": "English",
        "translation_variant": "British English",
        "transliterate": False,
        "context": "en la playa",
        "type": "phrases",
        "count": 7,
        "exclude": ["la playa"],
    }
