"""Turning a raw model answer into a clean list of words.

Pure functions, no I/O: easy to test without calling any model.
1. validate with a Pydantic schema, 2. clean, 3. drop duplicates,
4. trim to the requested count (top-ups are handled in app.generation).
"""

import re
import unicodedata
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

MAX_FIELD_LENGTH = 150


class LlmItem(BaseModel):
    term: str
    translation: str
    transliteration: str | None = None


class LlmOutput(BaseModel):
    """Also the JSON Schema sent to the model (structured output)."""

    items: list[LlmItem]


@dataclass(frozen=True)
class Word:
    term: str
    translation: str
    transliteration: str | None


class InvalidOutputError(Exception):
    """The model answer is not valid JSON or does not match the schema."""


def parse_output(raw: str) -> list[LlmItem]:
    try:
        return LlmOutput.model_validate_json(raw).items
    except ValidationError as exc:
        raise InvalidOutputError(str(exc.errors(include_input=False))) from exc


# "1.", "2)", "(3)", "4:", "-", "•", "*" at the start of a line
_LIST_MARKER = re.compile(r"^(?:\(?\d{1,3}[.):\]]|[-–—•*·])\s*")
_QUOTE_PAIRS = {'"': '"', "'": "'", "„": "”", "“": "”", "«": "»", "‘": "’"}
_TRAILING = ",;:"


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFC", value)
    text = " ".join(text.split())  # trims and collapses all whitespace incl. newlines
    text = _LIST_MARKER.sub("", text)
    if len(text) >= 2 and _QUOTE_PAIRS.get(text[0]) == text[-1]:
        text = text[1:-1].strip()
    return text.rstrip(_TRAILING).strip()


_DIGITS_INSIDE_WORD = re.compile(r"(?=([^\W\d_])\d+([^\W\d_]))")


def is_garbled(text: str) -> bool:
    """Broken model output such as "b02l" instead of "ból", or control characters.

    Digits between two lowercase letters do not occur in vocabulary ("H2O", "5G", "m2" pass).
    PostgreSQL also rejects NUL characters, so control characters must not get through.
    """
    if any(unicodedata.category(ch) == "Cc" for ch in text):
        return True
    return any(a.islower() and b.islower() for a, b in _DIGITS_INSIDE_WORD.findall(text))


def clean_items(items: list[LlmItem], needs_transliteration: bool) -> list[Word]:
    """Clean every field and drop empty, garbled or absurdly long entries."""
    words = []
    for item in items:
        term, translation = clean_text(item.term), clean_text(item.translation)
        if not term or not translation:
            continue
        if len(term) > MAX_FIELD_LENGTH or len(translation) > MAX_FIELD_LENGTH:
            continue
        translit = clean_text(item.transliteration) if needs_transliteration else ""
        if any(is_garbled(value) for value in (term, translation, translit)):
            continue  # a top-up call replaces it
        words.append(Word(term, translation, translit[:MAX_FIELD_LENGTH] or None))
    return words


def dedupe_key(term: str) -> str:
    return term.casefold()


def merge_unique(existing: list[Word], new: list[Word]) -> list[Word]:
    """Append `new` to `existing`, skipping terms already present (case-insensitive)."""
    seen = {dedupe_key(w.term) for w in existing}
    result = list(existing)
    for word in new:
        key = dedupe_key(word.term)
        if key not in seen:
            seen.add(key)
            result.append(word)
    return result


def process(raw: str, needs_transliteration: bool) -> list[Word]:
    """Validate, clean and deduplicate one model answer. Raises InvalidOutputError."""
    return merge_unique([], clean_items(parse_output(raw), needs_transliteration))
