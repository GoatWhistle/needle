from dataclasses import dataclass

from app.domain.catalog_identity import catalog_key

_TARGETS = {
    "smb": ("коммерческая", "малый и средний бизнес", "юрлицо"),
    "corporate": ("коммерческая", "крупный бизнес", "юрлицо"),
    "government": ("государственная", "", "юрлицо"),
    "individual": ("для дома", "", "физлицо"),
}
_FIELDS = ("тип организации", "размер организации", "пользователь")
_KNOWN = (
    {"коммерческая", "академическая", "государственная", "некоммерческая", "для дома"},
    {"крупный бизнес", "малый и средний бизнес"},
    {"юрлицо", "физлицо", "нко"},
)


@dataclass(frozen=True, slots=True)
class Buyer:
    segment: str
    vendors: frozenset[str]

    def evidence(self, attributes: dict[str, list[str]]) -> tuple[int, dict[str, list[str]]]:
        values = {catalog_key(k): (k, vals) for k, vals in attributes.items()}
        matches = {}
        conflicts = False
        for field, target, known in zip(_FIELDS, _TARGETS[self.segment], _KNOWN, strict=True):
            if not target or field not in values:
                continue
            label, entries = values[field]
            matching = [v for v in entries if catalog_key(v) == target]
            if matching:
                matches[label] = matching
            elif any(catalog_key(v) in known for v in entries):
                conflicts = True
        return (-1 if conflicts else len(matches)), matches
