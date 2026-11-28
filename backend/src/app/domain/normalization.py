import re
from functools import lru_cache

from pymorphy3 import MorphAnalyzer  # type: ignore[import-untyped]  # no library stubs

from app.domain.catalog_identity import catalog_key

_EN_KEYS = "qwertyuiop[]asdfghjkl;'zxcvbnm,."
_RU_KEYS = "йцукенгшщзхъфывапролджэячсмитьбю"
_LAYOUT = str.maketrans(_EN_KEYS + _RU_KEYS, _RU_KEYS + _EN_KEYS)
_TRANSLIT = dict(
    zip(
        "абвгде жзийклмнопрстуфхцчшщъыьэюя".replace(" ", ""),
        [
            "a",
            "b",
            "v",
            "g",
            "d",
            "e",
            "zh",
            "z",
            "i",
            "y",
            "k",
            "l",
            "m",
            "n",
            "o",
            "p",
            "r",
            "s",
            "t",
            "u",
            "f",
            "kh",
            "ts",
            "ch",
            "sh",
            "shch",
            "_",
            "y",
            "_",
            "e",
            "yu",
            "ya",
        ],
        strict=True,
    )
)
_ALIASES = {
    "автокад": "autocad",
    "автодеск": "autodesk",
    "фотошоп": "photoshop",
    "ворд": "word",
    "эксель": "excel",
    "аутлук": "outlook",
    "вмвар": "vmware",
    "зум": "zoom",
    "тимс": "teams",
    "астра": "astra",
    "линукс": "linux",
    "linuks": "linux",
    "линуксом": "linux",
    "винда": "windows",
    "винды": "windows",
    "виндовс": "windows",
    "виндоус": "windows",
    "виндос": "windows",
    "микрософт": "microsoft",
    "майкрософт": "microsoft",
    "майкрософтский": "microsoft",
    "микрософтский": "microsoft",
    "мелкософт": "microsoft",
    "каспер": "kaspersky",
    "касперский": "kaspersky",
    "касперского": "kaspersky",
    "касперски": "kaspersky",
    "касперскей": "kaspersky",
    "kasperskiy": "kaspersky",
    "криптопро": "криптопро",
    "криптопра": "криптопро",
    "cryptopro": "криптопро",
    "kriptоpro": "криптопро",
    "kriptopro": "криптопро",
    "цсп": "csp",
    "ксп": "csp",
    "энидеск": "anydesk",
    "анидеск": "anydesk",
    "макспатрол": "maxpatrol",
    "макспатрул": "maxpatrol",
    "еpp": "endpoint protection platform",
    "epp": "endpoint protection platform",
    "офис": "office",
    "оффис": "office",
    "бекап": "бэкап",
    "бэкап": "бэкап",
    "бэкапить": "бэкап",
    "бекапить": "бэкап",
    "backup": "бэкап",
    "кибер": "кибер",
    "кибербэкап": "кибер бэкап",
    "кибербекап": "кибер бэкап",
    "киберпротект": "киберпротект",
    "энтипоинт": "endpoint",
    "секьюрити": "security",
    "смол": "small",
    "смолл": "small",
    "ксос": "small office security",
    "ksos": "small office security",
    "server": "сервер",
    "серверный": "серверный",
    "антивирь": "антивирус",
    "антивир": "антивирус",
    "antivirus": "антивирус",
    "месяц": "мес",
    "годовой": "год",
}
_PHRASES = {
    "макс патрол": "maxpatrol",
    "max patrol": "maxpatrol",
    "крипто про": "криптопро",
    "crypto pro": "криптопро",
    "any desk": "anydesk",
    "эни деск": "anydesk",
    "астралинух": "astra linux",
    "астралинукс": "astra linux",
    "astralinux": "astra linux",
    "майкрософт офис": "microsoft office",
}
_STOP = frozenset(
    [
        "и",
        "для",
        "на",
        "в",
        "с",
        "по",
        "от",
        "к",
        "из",
        "а",
        "the",
        "for",
        "of",
        "and",
        "купить",
        "нужен",
        "нужна",
        "найти",
    ]
)


@lru_cache(maxsize=1)
def _morph() -> MorphAnalyzer:
    return MorphAnalyzer()


@lru_cache(maxsize=16384)
def is_known_cyrillic_word(word: str) -> bool:
    return bool(re.fullmatch("[а-яё]+", word) and _morph().word_is_known(word))


@lru_cache(maxsize=50000)
def _word(word: str) -> str:
    if word in _ALIASES:
        return _ALIASES[word]
    if len(word) > 2 and re.fullmatch("[а-я]+", word):
        parses = _morph().parse(word)
        for parse in parses:
            alias = _ALIASES.get(str(parse.normal_form))
            if alias:
                return alias
        word = str(parses[0].normal_form)
    return _ALIASES.get(word, word)


@lru_cache(maxsize=40000)
def normalize(text: str) -> str:
    words = " " + catalog_key(text) + " "
    for phrase, canonical in _PHRASES.items():
        words = words.replace(" " + phrase + " ", " " + canonical + " ")
    return " ".join(_word(word) for word in words.split() if word not in _STOP)


def layout(text: str) -> str:
    return text.casefold().translate(_LAYOUT)


def transliterate(text: str) -> str:
    return "".join(_TRANSLIT.get(ch, ch) for ch in text).replace("_", "")


def alias_surfaces() -> tuple[tuple[str, str], ...]:
    return tuple(_ALIASES.items())
