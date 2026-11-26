import pytest

from app.processing import (
    InvalidOutputError,
    LlmItem,
    Word,
    clean_items,
    clean_text,
    is_garbled,
    merge_unique,
    parse_output,
    process,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  der   Tisch ", "der Tisch"),
        ("1. der Tisch", "der Tisch"),
        ("12) la mesa", "la mesa"),
        ("(3) il conto", "il conto"),
        ("- bread", "bread"),
        ("• bread", "bread"),
        ('"bread"', "bread"),
        ("„chleb”", "chleb"),
        ("«pain»", "pain"),
        ("bread,", "bread"),
        ("bread;\n", "bread"),
        ("line\nbreak", "line break"),
        ("Where is the toilet?", "Where is the toilet?"),
        ("l'addition", "l'addition"),
        ("", ""),
        (None, ""),
        ("   ", ""),
    ],
)
def test_clean_text(raw, expected):
    assert clean_text(raw) == expected


def test_clean_text_normalizes_unicode():
    decomposed = "café"  # e + combining acute
    assert clean_text(decomposed) == "café"


def test_parse_output_valid():
    items = parse_output('{"items": [{"term": "a", "translation": "b", "transliteration": null}]}')
    assert items == [LlmItem(term="a", translation="b", transliteration=None)]


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "chleb, woda, sól",  # the 2023 comma-separated format
        '{"items": [{"term": "a"}]}',  # missing translation
        '{"words": []}',  # wrong key
        '[{"term": "a", "translation": "b"}]',  # not an object
        '{"items": [{"term": 5, "translation": "b"}]}',  # wrong type
    ],
)
def test_parse_output_invalid(raw):
    with pytest.raises(InvalidOutputError):
        parse_output(raw)


def test_clean_items_drops_empty_and_too_long():
    items = [
        LlmItem(term="  ", translation="x"),
        LlmItem(term="ok", translation=""),
        LlmItem(term="x" * 200, translation="long"),
        LlmItem(term="1. good", translation=" dobry "),
    ]
    assert clean_items(items, needs_transliteration=False) == [Word("good", "dobry", None)]


def test_transliteration_only_for_non_latin():
    item = LlmItem(term="вода", translation="woda", transliteration=" voda ")
    assert clean_items([item], needs_transliteration=True)[0].transliteration == "voda"
    assert clean_items([item], needs_transliteration=False)[0].transliteration is None
    empty = LlmItem(term="вода", translation="woda", transliteration="")
    assert clean_items([empty], needs_transliteration=True)[0].transliteration is None


def test_merge_unique_is_case_insensitive():
    existing = [Word("der Tisch", "stół", None)]
    new = [Word("Der Tisch", "stolik", None), Word("das Brot", "chleb", None), Word("DAS BROT", "x", None)]
    assert [w.term for w in merge_unique(existing, new)] == ["der Tisch", "das Brot"]


def test_process_cleans_and_dedupes():
    raw = (
        '{"items": ['
        '{"term": "1. Water", "translation": "woda", "transliteration": null},'
        '{"term": "water", "translation": "woda", "transliteration": null},'
        '{"term": "", "translation": "nic", "transliteration": null},'
        '{"term": "2. bread", "translation": "chleb,", "transliteration": null}'
        "]}"
    )
    assert process(raw, needs_transliteration=False) == [
        Word("Water", "woda", None),
        Word("bread", "chleb", None),
    ]


@pytest.mark.parametrize("text", ["b02l", "zdrow3a", "а1б", "nul\x00byte"])
def test_garbled_output_is_detected(text):
    assert is_garbled(text)


@pytest.mark.parametrize("text", ["ból", "H2O", "5G", "m2", "B2B", "mp3-плеер", "COVID-19", "24 godziny"])
def test_legitimate_digits_are_kept(text):
    assert not is_garbled(text)


def test_clean_items_drops_garbled_entries():
    items = [LlmItem(term="pain", translation="b02l"), LlmItem(term="cough", translation="kaszel")]
    assert clean_items(items, needs_transliteration=False) == [Word("cough", "kaszel", None)]
