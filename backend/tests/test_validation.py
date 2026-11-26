import pytest

VALID = {
    "learn_language": "de",
    "translation_language": "pl",
    "context": "w restauracji",
    "kind": "words",
    "count": 10,
}


def post(client, **changes):
    body = {**VALID, **changes}
    body = {k: v for k, v in body.items() if v is not ...}
    return client.post("/api/sets", json=body)


def assert_invalid(response, field):
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "VALIDATION_ERROR", "fields": [field]}}


def test_valid_request(client):
    assert post(client).status_code == 201


@pytest.mark.parametrize(
    ("learn", "target"),
    [("pl", "pl"), ("en-GB", "en-US"), ("en-US", "en-GB")],
)
def test_same_language_is_not_a_pair(client, learn, target):
    assert_invalid(post(client, learn_language=learn, translation_language=target), "translation_language")


@pytest.mark.parametrize(
    ("learn", "target"), [("en-GB", "pl"), ("pl", "en-US"), ("es", "en-GB"), ("ru", "it"), ("fr", "de")]
)
def test_any_pair_of_different_languages(client, learn, target):
    assert post(client, learn_language=learn, translation_language=target).status_code == 201


@pytest.mark.parametrize("code", ["xx", "ar", "EN-GB", "en", ""])
def test_unknown_language(client, code):
    assert_invalid(post(client, learn_language=code), "learn_language")


@pytest.mark.parametrize("count", [1, 21, 0, -5, "ten", 2.5])
def test_count_out_of_range(client, count):
    assert_invalid(post(client, count=count), "count")


@pytest.mark.parametrize("count", [2, 20])
def test_count_bounds(client, count):
    response = post(client, count=count)
    assert response.status_code == 201
    assert len(response.json()["words"]) == count


@pytest.mark.parametrize("context", ["", " ", "a", "x" * 101, "line\nbreak", "tab\there", "zero​width"])
def test_invalid_context(client, context):
    assert_invalid(post(client, context=context), "context")


def test_context_is_trimmed_and_100_chars_allowed(client):
    response = post(client, context="  " + "x" * 100 + "  ")
    assert response.status_code == 201
    assert response.json()["context"] == "x" * 100


def test_invalid_kind(client):
    assert_invalid(post(client, kind="sentences"), "kind")


def test_removed_frequency_option_is_rejected(client):
    assert_invalid(post(client, frequency="common"), "frequency")


@pytest.mark.parametrize("code", ["el", "uk", "bg", "hu"])
def test_languages_not_offered_are_rejected(client, code):
    assert_invalid(post(client, learn_language=code), "learn_language")
    assert_invalid(post(client, translation_language=code), "translation_language")


def test_unknown_field_is_rejected(client):
    assert_invalid(post(client, user_id="123"), "user_id")


def test_missing_field(client):
    assert_invalid(post(client, context=...), "context")


def test_defaults(client):
    response = client.post(
        "/api/sets", json={"learn_language": "de", "translation_language": "pl", "context": "kawiarnia"}
    )
    assert response.status_code == 201
    body = response.json()
    assert (body["kind"], len(body["words"])) == ("words", 10)
