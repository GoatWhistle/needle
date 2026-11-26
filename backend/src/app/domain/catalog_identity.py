import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass

from rapidfuzz import fuzz


def catalog_key(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    return " ".join(re.findall(r"[^\W_]+", folded))


@dataclass(frozen=True, slots=True)
class HardwarePosition:
    id: int
    vendor: str
    category: int
    name: str


def group_hardware(items: list[HardwarePosition]) -> dict[int, int]:
    buckets: dict[tuple[str, int, tuple[str, ...]], list[tuple[str, int]]] = defaultdict(list)
    result: dict[int, int] = {}
    for item in sorted(items, key=lambda item: item.id):
        name = catalog_key(item.name)
        digits = tuple(re.findall(r"\d+", name))
        representatives = buckets[item.vendor, item.category, digits]
        for candidate, family_id in representatives:
            if fuzz.ratio(name, candidate, score_cutoff=97):
                result[item.id] = family_id
                break
        else:
            result[item.id] = -item.id
            representatives.append((name, -item.id))
    return result
