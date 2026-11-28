from dataclasses import dataclass
from typing import Literal

type JargonKind = Literal["slang", "abbreviation", "transliteration", "typo", "task_phrase"]
type Language = Literal["ru", "en"]
type TargetType = Literal["scope", "line", "vendor"]
type MatchMode = Literal["standalone", "phrase"]


@dataclass(frozen=True, slots=True)
class JargonTarget:
    kind: TargetType
    id: str


@dataclass(frozen=True, slots=True)
class JargonEntry:
    form: str
    target: JargonTarget
    kind: JargonKind
    language: Language
    source: str
    match: MatchMode


@dataclass(frozen=True, slots=True)
class ProductLine:
    id: str
    name: str
    scope: str
    role: str | None
    family_ids: tuple[int, ...]
    source: str


@dataclass(frozen=True, slots=True)
class JargonDictionary:
    entries: tuple[JargonEntry, ...] = ()
    lines: tuple[ProductLine, ...] = ()
