import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from app.domain.catalog_identity import catalog_key

type PurchaseMode = Literal["new", "renewal", "migration", "upgrade", "addon", "support"]
type CapacityUnit = Literal["device", "user"]
type CheckState = Literal["verified", "unknown", "mismatch"]

_MODES = re.compile(
    r"\b(?:(?P<migration>миграци\w*|перекр[её]стн\w* обновлени\w*|cross[- ]grade|migration)"
    r"|(?P<renewal>продлени\w*|продлить|renewal)"
    r"|(?P<upgrade>обновлени\w*|обновить|upgrade)"
    r"|(?P<addon>дополнени\w*|расширени\w* лицензии|модуль|add[- ]on)"
    r"|(?P<support>техподдержк\w*|техническ\w* поддержк\w*|support)"
    r"|(?P<new>нов\w* лицензи\w*|первичн\w* лицензи\w*|new licen[cs]e|full licen[cs]e))\b",
    re.IGNORECASE,
)
_SUPPORT_PURPOSE = re.compile(
    r"\b(?:для|for|служб\w*|отдел\w*|команд\w*|сотрудник\w*|specialists?|team|helpdesk)"
    r"\s*(?:(?:служб\w*|отдел\w*|команд\w*|сотрудник\w*|technical|tech)\s+)?$",
    re.IGNORECASE,
)
_SUPPORT_OPERATOR = re.compile(
    r"^\s+(?:agents?|teams?|staff|specialists?|engineers?)\b", re.IGNORECASE
)
_UNITS = r"(?P<device>пк|компьютер\w*|устройств\w*|рабочи[ех] станци\w*|devices?|pcs?)|(?P<user>пользовател\w*|users?)"
_QUANTITY = rf"(?P<number>[0-9]{{1,7}}(?:[ \u00a0][0-9]{{3}})?)\s*(?:{_UNITS})\b"
_QUERY_CAPACITY = re.compile(rf"(?<![\w.,-])(?:(?:на|для|for)\s+)?{_QUANTITY}", re.IGNORECASE)
_TITLE_CAPACITY = re.compile(rf"\b(?:на|for)\s+{_QUANTITY}", re.IGNORECASE)
_RANGE = re.compile(r"\b(?:до|от|up to|from)\s*$|[–—-]\s*$", re.IGNORECASE)
_TYPES: dict[str, PurchaseMode] = {
    "полная версия": "new",
    "базовая": "new",
    "full": "new",
    "полная": "new",
    "новая лицензия": "new",
    "подписка": "new",
    "продление": "renewal",
    "миграция": "migration",
    "перекрестное обновление": "migration",
    "обновление": "upgrade",
    "модуль": "addon",
    "дополнение": "addon",
    "расширение лицензии": "addon",
    "техподдержка": "support",
    "техническая поддержка": "support",
}
_BUNDLED_UPDATES = re.compile(r"\bподписк\w* на обновлени\w*\b", re.IGNORECASE)
_STANDALONE_TITLE = re.compile(
    r"\b(?:подписка|лицензия в месяц при покупке на год)\b", re.IGNORECASE
)
_CERTIFIED_MEDIA_PACK = re.compile(r"\bKaspersky\b.*\b(Certified\s+Media\s+Pack)\b", re.IGNORECASE)
_RETAIL_WINDOWS = re.compile(
    r"^Microsoft Windows 11 (?:Pro (FQC-10572)|Home(?: \(Домашняя\))? (KW9-00664)),? "
    r"электронный ключ\b",
    re.IGNORECASE,
)


_WINDOWS_DESKTOP_KEY = re.compile(
    r"Microsoft Windows 11 (?:Home|Pro) (?:\(Домашняя\) )?[A-Z0-9-]+, электронный ключ",
    re.IGNORECASE,
)
_DIGITAL_PERPETUAL = {
    "тип лицензии": "esd",
    "тип поставки": "электронная",
    "срок действия": "бессрочная",
}
_MODE_NAMES: dict[str, PurchaseMode] = {
    "new": "new",
    "renewal": "renewal",
    "migration": "migration",
    "upgrade": "upgrade",
    "addon": "addon",
    "support": "support",
}


@dataclass(frozen=True, slots=True)
class PurchaseConstraint:
    mode: PurchaseMode
    source: str | None


@dataclass(frozen=True, slots=True)
class CapacityConstraint:
    minimum: int
    unit: CapacityUnit
    source: str


@dataclass(frozen=True, slots=True)
class LicenseConstraints:
    purchase: tuple[PurchaseConstraint, ...] = ()
    capacity: tuple[CapacityConstraint, ...] = ()

    @property
    def explicit(self) -> bool:
        return bool(self.capacity or any(p.source for p in self.purchase))

    def for_software(self) -> "LicenseConstraints":
        return (
            self
            if self.purchase
            else LicenseConstraints((PurchaseConstraint("new", None),), self.capacity)
        )

    def retrieval_query(self, query: str) -> str:
        spans = [p.source for p in self.purchase if p.source] + [c.source for c in self.capacity]
        for span in sorted(set(spans), key=len, reverse=True):
            query = query.replace(span, " ")
        return " ".join(query.split())


@dataclass(frozen=True, slots=True)
class ConstraintCheck:
    field: Literal["purchase", "device", "user"]
    state: CheckState
    evidence: str | None = None
    source: Literal["feed", "title"] | None = None
    purchase: PurchaseMode | None = None


def _capacity(match: re.Match[str]) -> tuple[int, CapacityUnit]:
    amount = int(match["number"].replace(" ", "").replace("\u00a0", ""))
    return amount, "device" if match["device"] else "user"


def parse_constraints(query: str) -> LicenseConstraints:
    modes = {
        _MODE_NAMES[match.lastgroup]: match[0]
        for match in _MODES.finditer(query)
        if match.lastgroup is not None
        and (
            match.lastgroup != "support"
            or (
                not _SUPPORT_PURPOSE.search(query[: match.start()])
                and not _SUPPORT_OPERATOR.match(query[match.end() :])
            )
        )
    }
    capacities: dict[CapacityUnit, CapacityConstraint] = {}
    for match in _QUERY_CAPACITY.finditer(query):
        amount, unit = _capacity(match)
        if amount and not _RANGE.search(query[: match.start()]):
            previous = capacities.get(unit)
            if previous is None or amount > previous.minimum:
                capacities[unit] = CapacityConstraint(amount, unit, match[0])
    return LicenseConstraints(
        tuple(PurchaseConstraint(mode, text) for mode, text in modes.items()),
        tuple(capacities.values()),
    )


@lru_cache(maxsize=256)
def _feed_key(value: str) -> str:
    return catalog_key(value)


def purchase_fact(
    title: str, attributes: dict[str, list[str]]
) -> tuple[PurchaseMode | None, str | None, Literal["feed", "title"] | None]:
    if media := _CERTIFIED_MEDIA_PACK.search(title):
        return "addon", media[1], "title"
    raw = {
        value: _TYPES[_feed_key(value)]
        for key, values in attributes.items()
        if _feed_key(key) == "тип лицензии"
        for value in values
        if _feed_key(value) in _TYPES
    }
    marks = {
        _MODE_NAMES[match.lastgroup]: match[0]
        for match in _MODES.finditer(_BUNDLED_UPDATES.sub("", title))
        if match.lastgroup is not None
    }
    if (
        not raw
        and not marks
        and (retail := _RETAIL_WINDOWS.search(title))
        and any(
            _feed_key(key) == "тип лицензии" and any(_feed_key(value) == "esd" for value in values)
            for key, values in attributes.items()
        )
    ):
        return "new", retail.group(1) or retail.group(2), "title"
    if not raw and not marks and (standalone := _STANDALONE_TITLE.search(title)):
        return "new", standalone[0], "title"
    if not raw and not marks and _WINDOWS_DESKTOP_KEY.fullmatch(title):
        facts = {
            _feed_key(key): {_feed_key(value) for value in values}
            for key, values in attributes.items()
        }
        if all(facts.get(key) == {value} for key, value in _DIGITAL_PERPETUAL.items()):
            return "new", "электронный ключ", "title"
    if len(set(raw.values()) | marks.keys()) != 1:
        return None, None, None
    if raw:
        label, mode = next(iter(raw.items()))
        return mode, label, "feed"
    mode, evidence = next(iter(marks.items()))
    return mode, evidence, "title"


def check_license(
    constraints: LicenseConstraints, title: str, attributes: dict[str, list[str]]
) -> tuple[ConstraintCheck, ...]:
    mode, evidence, source = purchase_fact(title, attributes)
    checks = [
        ConstraintCheck(
            "purchase",
            "unknown" if mode is None else "verified" if mode == rule.mode else "mismatch",
            evidence,
            source,
            rule.mode,
        )
        for rule in constraints.purchase
    ]
    if constraints.capacity:
        checks.extend(_check_capacity(rule, title, attributes) for rule in constraints.capacity)
    return tuple(checks)


def _check_capacity(
    rule: CapacityConstraint, title: str, attributes: dict[str, list[str]]
) -> ConstraintCheck:
    facts = {
        amount: match[0]
        for match in _TITLE_CAPACITY.finditer(title)
        if (capacity := _capacity(match))[1] == rule.unit and (amount := capacity[0]) > 0
    }
    upper_bounds = {
        int(value.strip())
        for key, values in attributes.items()
        if rule.unit == "user" and _feed_key(key) == "к во пользователей до"
        for value in values
        if re.fullmatch(r"[1-9][0-9]{0,6}", value.strip())
    }
    if len(facts) == 1:
        sold, evidence = next(iter(facts.items()))
        if not upper_bounds or (len(upper_bounds) == 1 and sold <= min(upper_bounds)):
            return ConstraintCheck(
                rule.unit, "verified" if sold >= rule.minimum else "mismatch", evidence, "title"
            )
    if not facts and len(upper_bounds) == 1 and next(iter(upper_bounds)) < rule.minimum:
        return ConstraintCheck(rule.unit, "mismatch", str(next(iter(upper_bounds))), "feed")
    return ConstraintCheck(rule.unit, "unknown")
