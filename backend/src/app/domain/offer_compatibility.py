import re
from html import unescape

_OS = "Операционная система"
_PLATFORM = "Совместимая архитектура/платформа"
_OS_VERSION = "Версия ОС"
_PLATFORM_VERSION = "Версия платформы"

_LABELS = {
    "ос": _OS,
    "операционная система": _OS,
    "операционные системы": _OS,
    "поддерживаемые ос": _OS,
    "совместимые ос": _OS,
    "поддерживаемые операционные системы": _OS,
    "платформа": _PLATFORM,
    "совместимые платформы": _PLATFORM,
    "поддерживаемые платформы": _PLATFORM,
    "совместимая архитектура/платформа": _PLATFORM,
    "архитектура процессора": _PLATFORM,
    "версия ос": _OS_VERSION,
    "версия операционной системы": _OS_VERSION,
    "поддерживаемые версии ос": _OS_VERSION,
    "версия платформы": _PLATFORM_VERSION,
}

_FEED_FIELDS = {
    "язык интерфейса",
    "срок действия",
    "тип лицензии",
    "тип клиента",
    "минимальная покупка",
    "тип поставки",
    "тип продукта",
    "количество пользователей",
}

_VERSION = r"\d{1,4}(?:\.\d{1,4}){0,3}"
_OS_NAME = re.compile(
    rf"(?:(?:MS )?Windows(?: Server| Vista| XP| Mobile)?|Mac OSX|macOS|Unix|Linux|Android|iOS|"
    rf"CentOS|Debian|FreeBSD|Red Hat Enterprise Linux|SUSE Linux Enterprise(?: Server)?|Ubuntu|"
    rf"Astra ?Linux(?: Special Edition)?|AltLinux|РОСА(?: Хром)?|Альт(?: Рабочая станция)?|"
    rf"РЕД ОС|DOS)(?: {_VERSION})?(?: R2| SP\d)?"
    rf"(?: Home(?: Basic)?| Pro(?:fessional)?| Enterprise| Ultimate| Business)?"
    rf"(?: (?:32|64)-bit)?",
    re.IGNORECASE,
)
_PLATFORM_NAME = re.compile(
    r"x86-64|x86|x64|AMD64|ARM64|AArch64|ARMv[78]|Эльбрус \(VLIW\)|PC|Mac|RISC", re.IGNORECASE
)
_NEUTRAL = {"all platforms", "multiple platform", "другое или отсутствует", "не указано"}
_UNCERTAIN = re.compile(
    r"\b(?:не\s+(?!указан[оаы]?\b)|кроме\b|исключ\w*|только\s+для|"
    r"за\s+исключением|ожидается|планируется|если|except\w*|unsupported|not\b|only if)",
    re.IGNORECASE,
)
_FIELD_BREAK = re.compile(r"[•;\r\n]|<br\s*/?>", re.IGNORECASE)
_LIST_BREAK = re.compile(r"\s*(?:/|,|\s+и\s+|\s+или\s+|\s+or\s+)\s*", re.IGNORECASE)


def explicit_compatibility(description: str) -> dict[str, list[str]]:
    text = unescape(description)
    if _UNCERTAIN.search(text):
        return {}
    result: dict[str, list[str]] = {}
    for part in _FIELD_BREAK.split(text):
        part = " ".join(part.split()).strip()
        if not part:
            continue
        label, separator, value = part.partition(":")
        label = label.casefold().strip()
        if label in _FEED_FIELDS and separator and ":" not in value:
            continue
        dimension = _LABELS.get(label)
        if not dimension or not separator:
            return {}
        values = _LIST_BREAK.split(value.strip().removesuffix("."))
        for item in values:
            if item.casefold() in _NEUTRAL:
                continue
            if dimension in {_OS_VERSION, _PLATFORM_VERSION}:
                if not re.fullmatch(_VERSION, item):
                    return {}
                key = dimension
            elif _OS_NAME.fullmatch(item):
                key = _OS
            elif dimension == _PLATFORM and _PLATFORM_NAME.fullmatch(item):
                key = _PLATFORM
            else:
                return {}
            items = result.setdefault(key, [])
            if item.casefold() not in {v.casefold() for v in items}:
                items.append(item)
    for dimension, version in ((_OS, _OS_VERSION), (_PLATFORM, _PLATFORM_VERSION)):
        if len(result.get(dimension, [])) > 1 and version in result:
            return {}
    return result
