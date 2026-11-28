import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import ceil
from statistics import median
from typing import TypedDict
from unicodedata import category


class SpeechScore(TypedDict):
    word_errors: int
    reference_words: int
    character_errors: int
    reference_characters: int
    exact: bool


def clean(text: str) -> str:
    query = text.strip().lower()
    end = len(query)
    while end and (
        query[end - 1].isspace() or category(query[end - 1]).startswith("P")
    ):
        end -= 1
    return query[:end]


def words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.lower())


def distance(reference: Sequence[str], hypothesis: Sequence[str]) -> int:
    previous = list(range(len(hypothesis) + 1))
    for row, expected in enumerate(reference, start=1):
        current = [row]
        for column, actual in enumerate(hypothesis, start=1):
            current.append(
                min(
                    previous[column] + 1,
                    current[-1] + 1,
                    previous[column - 1] + (expected != actual),
                )
            )
        previous = current
    return previous[-1]


def score(reference: str, hypothesis: str) -> SpeechScore:
    expected, actual = words(reference), words(hypothesis)
    characters = " ".join(expected)
    return {
        "word_errors": distance(expected, actual),
        "reference_words": len(expected),
        "character_errors": distance(characters, " ".join(actual)),
        "reference_characters": len(characters),
        "exact": clean(reference) == clean(hypothesis),
    }


def latency(samples: Sequence[float]) -> dict[str, int | float | None]:
    if not samples:
        return {"n": 0, "p50": None, "p95": None}
    return {
        "n": len(samples),
        "p50": median(samples),
        "p95": sorted(samples)[ceil(0.95 * len(samples)) - 1],
    }


def first_family(payload: Mapping[str, object]) -> int | None:
    groups = payload.get("groups")
    if not isinstance(groups, list):
        raise TypeError("Search response has no groups")
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("products"), list):
            raise TypeError("Search group has no products")
        if products := group["products"]:
            if not isinstance(products[0], dict):
                raise TypeError("Search card is malformed")
            family = products[0].get("family_id")
            if not isinstance(family, int) or isinstance(family, bool):
                raise TypeError("First search card has no family identifier")
            return family
    return None


@dataclass(frozen=True)
class SearchResult:
    status: int | None
    first_family: int | None = None
    code: str | None = None


def compare_search(typed: SearchResult, voice: SearchResult | None) -> str:
    if typed.status != 200 or typed.code:
        return (
            "both_error"
            if voice and (voice.status != 200 or voice.code)
            else "typed_error"
        )
    if voice is None:
        return "voice_skipped"
    if voice.status != 200 or voice.code:
        return "voice_error"
    if typed.first_family is None:
        return "both_empty" if voice.first_family is None else "typed_empty"
    if voice.first_family is None:
        return "voice_empty"
    return (
        "same_family"
        if typed.first_family == voice.first_family
        else "different_family"
    )


def missed_brands(
    identifier: str, hypothesis: str, brands: Mapping[str, Mapping[str, Sequence[str]]]
) -> list[str]:
    text = f" {' '.join(words(hypothesis))} "
    return [
        name
        for name, spellings in brands.get(identifier, {}).items()
        if all(f" {' '.join(words(spelling))} " not in text for spelling in spellings)
    ]
