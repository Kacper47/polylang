from app.api.deps import get_provider
from app.languages import LanguageCode
from app.llm.base import LlmProviderError
from app.main import app
from tests.conftest import ScriptedProvider, items_json


def generate(client, **body):
    payload = {"learn_language": "de", "translation_language": "pl", "context": "restauracja", **body}
    return client.post("/api/sets", json=payload)


def test_languages_endpoint_matches_the_single_list(client):
    languages = client.get("/api/languages").json()
    assert [lang["code"] for lang in languages] == [c.value for c in LanguageCode]
    ru = next(lang for lang in languages if lang["code"] == "ru")
    assert ru == {"code": "ru", "flag": "ru", "tts": "ru-RU", "script": "cyrillic", "enabled": True}
    offered = {lang["code"] for lang in languages if lang["enabled"]}
    assert offered == {"pl", "en-GB", "en-US", "de", "fr", "es", "it", "ru"}


def test_meta_reports_demo_mode(client):
    assert client.get("/api/meta").json()["demo_mode"] is True


def test_generate_with_mock_returns_requested_words(client):
    response = generate(client, count=7)
    assert response.status_code == 201
    body = response.json()
    words = body["words"]
    assert len(words) == 7
    assert [w["position"] for w in words] == list(range(1, 8))
    assert len({w["term"].casefold() for w in words}) == 7
    assert words[0] == {
        "position": 1,
        "term": "die Speisekarte",
        "translation": "karta dań",
        "transliteration": None,
    }
    assert body["learn_language"] == "de" and body["context"] == "restauracja"


def test_translation_into_english_respects_variant(client):
    us = generate(client, learn_language="pl", translation_language="en-US", count=3).json()["words"]
    gb = generate(client, learn_language="pl", translation_language="en-GB", count=3).json()["words"]
    assert us[2]["translation"] == "check"
    assert gb[2]["translation"] == "bill"


def test_non_latin_script_has_transliteration(client):
    words = generate(client, learn_language="ru", translation_language="en-GB", count=20).json()["words"]
    assert len(words) == 20
    assert all(w["transliteration"] for w in words)
    assert words[0]["term"] == "меню"


def test_latin_script_has_no_transliteration(client):
    words = generate(client, learn_language="es", translation_language="ru", count=5).json()["words"]
    assert all(w["transliteration"] is None for w in words)


def test_provider_error_returns_only_a_code(client):
    app.dependency_overrides[get_provider] = lambda: ScriptedProvider(LlmProviderError("key sk-secret"))
    response = generate(client)
    assert response.status_code == 502
    assert response.json() == {"error": {"code": "LLM_UNAVAILABLE", "fields": []}}
    assert "secret" not in response.text


def test_invalid_output_twice_returns_code(client):
    app.dependency_overrides[get_provider] = lambda: ScriptedProvider("bad", "bad")
    response = generate(client)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "LLM_INVALID_OUTPUT"


def test_unknown_route_returns_code(client):
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def count(db, table):
    from sqlalchemy import text

    return db.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


def test_set_is_saved_and_readable_by_id(client, db):
    created = generate(client, learn_language="ru", translation_language="pl", count=5).json()
    response = client.get(f"/api/sets/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created
    assert count(db, "sets") == 1 and count(db, "words") == 5


def test_every_call_is_logged_with_set_id(client, db):
    from sqlalchemy import text

    set_id = generate(client).json()["id"]
    row = db.execute(text("SELECT provider, status, set_id::text, input_tokens > 0 FROM generations")).one()
    assert tuple(row) == ("mock", "ok", set_id, True)


def test_failed_calls_are_logged_without_set(client, db):
    from sqlalchemy import text

    app.dependency_overrides[get_provider] = lambda: ScriptedProvider("bad", "bad")
    assert generate(client).status_code == 502
    rows = db.execute(text("SELECT status, set_id FROM generations ORDER BY id")).all()
    assert [tuple(r) for r in rows] == [("invalid_output", None), ("invalid_output", None)]
    assert count(db, "sets") == 0


def test_unknown_or_malformed_set_id_is_not_found(client):
    for set_id in ["00000000-0000-0000-0000-000000000000", "not-a-uuid", "1"]:
        response = client.get(f"/api/sets/{set_id}")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"


def test_mock_sets_are_marked_as_demo(client):
    assert generate(client).json()["demo"] is True
    app.dependency_overrides[get_provider] = lambda: ScriptedProvider(items_json("a", "b"))
    assert generate(client, count=2).json()["demo"] is False


def test_add_words_appends_after_the_last_position(client, db):
    created = generate(client, count=8).json()
    response = client.post(f"/api/sets/{created['id']}/words", json={"count": 10})
    assert response.status_code == 200
    words = response.json()["words"]
    assert len(words) == 18
    assert [w["position"] for w in words] == list(range(1, 19))
    assert words[:8] == created["words"]
    assert len({w["term"].casefold() for w in words}) == 18
    assert count(db, "generations") == 2
    assert client.get(f"/api/sets/{created['id']}").json()["words"] == words


def test_add_words_sends_existing_terms_and_drops_repeats(client):
    created = generate(client, count=2).json()
    first = created["words"][0]["term"]
    provider = ScriptedProvider(items_json(first, "neu"), items_json("neu", "zwei"))
    app.dependency_overrides[get_provider] = lambda: provider
    words = client.post(f"/api/sets/{created['id']}/words", json={"count": 2}).json()["words"]
    assert provider.prompts[0].data["exclude"] == [w["term"] for w in created["words"]]
    assert provider.prompts[0].data["context"] == "restauracja"
    # The repeat is dropped, so one top-up asks for the missing word.
    assert [w["term"] for w in words[2:]] == ["neu", "zwei"]


def test_set_stops_at_40_words(client):
    app.dependency_overrides[get_provider] = lambda: ScriptedProvider(
        items_json(*[f"w{i}" for i in range(20)]),
        items_json(*[f"x{i}" for i in range(20)]),
        items_json(*[f"y{i}" for i in range(20)]),
    )
    set_id = generate(client, count=20).json()["id"]
    assert len(client.post(f"/api/sets/{set_id}/words", json={"count": 15}).json()["words"]) == 35
    assert len(client.post(f"/api/sets/{set_id}/words", json={"count": 20}).json()["words"]) == 40
    full = client.post(f"/api/sets/{set_id}/words", json={"count": 5})
    assert full.status_code == 409
    assert full.json()["error"]["code"] == "SET_FULL"


def test_add_words_validation_and_unknown_set(client):
    set_id = generate(client, count=2).json()["id"]
    for bad in [{"count": 0}, {"count": 21}, {"count": 5, "context": "x"}]:
        assert client.post(f"/api/sets/{set_id}/words", json=bad).status_code == 422
    assert client.post("/api/sets/00000000-0000-0000-0000-000000000000/words", json={}).status_code == 404
