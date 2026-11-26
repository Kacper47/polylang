"""The single source of truth for supported languages.

The frontend receives this list from `GET /api/languages` and the codes
as an enum in the OpenAPI schema, so a language is added in one place.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

Script = Literal["latin", "cyrillic", "greek"]


class LanguageCode(StrEnum):
    PL = "pl"
    EN_GB = "en-GB"
    EN_US = "en-US"
    DE = "de"
    FR = "fr"
    IT = "it"
    ES = "es"
    PT = "pt"
    NL = "nl"
    SV = "sv"
    NO = "no"
    DA = "da"
    FI = "fi"
    HU = "hu"
    RO = "ro"
    BG = "bg"
    EL = "el"
    UK = "uk"
    RU = "ru"


@dataclass(frozen=True)
class Language:
    code: LanguageCode
    name: str  # English name, used in the prompt
    variant: str | None  # regional variant, used in the prompt
    flag: str  # ISO 3166 country code for flagcdn.com
    tts: str  # BCP 47 tag for the Web Speech API
    script: Script

    @property
    def base(self) -> str:
        """`en-GB` and `en-US` share the base `en`, so they never form a pair."""
        return self.code.split("-")[0]

    @property
    def needs_transliteration(self) -> bool:
        return self.script != "latin"


_ALL = [
    Language(LanguageCode.PL, "Polish", None, "pl", "pl-PL", "latin"),
    Language(LanguageCode.EN_GB, "English", "British English", "gb", "en-GB", "latin"),
    Language(LanguageCode.EN_US, "English", "American English", "us", "en-US", "latin"),
    Language(LanguageCode.DE, "German", None, "de", "de-DE", "latin"),
    Language(LanguageCode.FR, "French", None, "fr", "fr-FR", "latin"),
    Language(LanguageCode.IT, "Italian", None, "it", "it-IT", "latin"),
    Language(LanguageCode.ES, "Spanish", "Spanish as spoken in Spain", "es", "es-ES", "latin"),
    Language(LanguageCode.PT, "Portuguese", "European Portuguese", "pt", "pt-PT", "latin"),
    Language(LanguageCode.NL, "Dutch", None, "nl", "nl-NL", "latin"),
    Language(LanguageCode.SV, "Swedish", None, "se", "sv-SE", "latin"),
    Language(LanguageCode.NO, "Norwegian", "Bokmål", "no", "nb-NO", "latin"),
    Language(LanguageCode.DA, "Danish", None, "dk", "da-DK", "latin"),
    Language(LanguageCode.FI, "Finnish", None, "fi", "fi-FI", "latin"),
    Language(LanguageCode.HU, "Hungarian", None, "hu", "hu-HU", "latin"),
    Language(LanguageCode.RO, "Romanian", None, "ro", "ro-RO", "latin"),
    Language(LanguageCode.BG, "Bulgarian", None, "bg", "bg-BG", "cyrillic"),
    Language(LanguageCode.EL, "Greek", None, "gr", "el-GR", "greek"),
    Language(LanguageCode.UK, "Ukrainian", None, "ua", "uk-UA", "cyrillic"),
    Language(LanguageCode.RU, "Russian", None, "ru", "ru-RU", "cyrillic"),
]

LANGUAGES: dict[LanguageCode, Language] = {lang.code: lang for lang in _ALL}

# Offered for new sets. The others stay defined so older sets still display; re-enabling a
# language is one line here, after checking the model's quality for it.
ENABLED: frozenset[LanguageCode] = frozenset(
    {
        LanguageCode.PL,
        LanguageCode.EN_GB,
        LanguageCode.EN_US,
        LanguageCode.DE,
        LanguageCode.FR,
        LanguageCode.ES,
        LanguageCode.IT,
        LanguageCode.RU,
    }
)

assert set(LANGUAGES) == set(LanguageCode), "every code needs a Language entry"


def get_language(code: LanguageCode) -> Language:
    return LANGUAGES[code]
