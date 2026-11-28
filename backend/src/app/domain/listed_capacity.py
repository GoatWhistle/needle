import re
from dataclasses import dataclass
from typing import Literal

type ListedUnit = Literal["device", "user", "node"]

_TITLE = re.compile(
    r"\b(?:на|и|for)\s+(?P<count>[1-9]\d{0,6})\s+"
    r"(?:(?P<node>уз(?:лов|ла|ел)|nodes?)|"
    r"(?P<user>пользовател\w*|users?)|"
    r"(?P<device>пк|компьютер\w*|устройств\w*|devices?|pcs?))\b",
    re.IGNORECASE,
)
_LINEAR = re.compile(
    r"^цена за единицу, одинаковая при любом количестве$", re.IGNORECASE
)


@dataclass(frozen=True, slots=True)
class ListedCapacity:
    count: int
    unit: ListedUnit
    linear_price: bool


def listed_capacity(title: str, source: dict[str, list[str]]) -> ListedCapacity | None:
    matches = list(_TITLE.finditer(title))
    if len(matches) != 1:
        return None
    match = matches[0]
    unit: ListedUnit = "node" if match["node"] else "user" if match["user"] else "device"
    count = int(match["count"])
    linear = count == 1 and any(
        _LINEAR.fullmatch(value.strip())
        for key, values in source.items()
        if key.casefold() == "модель ценообразования"
        for value in values
    )
    return ListedCapacity(count, unit, linear)
