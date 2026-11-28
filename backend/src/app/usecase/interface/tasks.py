from dataclasses import dataclass
from typing import Literal, Protocol

from app.domain.inference import Usage
from app.domain.model_selection import CandidateCard, ModelSelection
from app.domain.query_reading import CatalogMap, QueryReading
from app.domain.search import Intent, SearchFamily


@dataclass(frozen=True, slots=True)
class TaskAnswer[T]:
    value: T
    usage: Usage
    cached: bool


@dataclass(frozen=True, slots=True)
class Verdict:
    family_id: int
    verdict: Literal["exact", "substitute", "irrelevant"]


@dataclass(frozen=True, slots=True)
class FamilyFacts:
    family_id: int
    purpose: str
    attributes: tuple[str, ...]
    synonyms: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Diagnosis:
    cause: Literal["catalog_gap", "not_found", "unavailable", "ambiguous"]
    synonym: str | None
    family_id: int | None


class IntentParser(Protocol):
    async def parse(
        self, query: str, previous: Intent, candidates: tuple[SearchFamily, ...]
    ) -> TaskAnswer[Intent]: ...


class CandidateJudge(Protocol):
    async def judge(
        self, query: str, candidates: tuple[SearchFamily, ...]
    ) -> TaskAnswer[tuple[Verdict, ...]]: ...


class FamilyEnricher(Protocol):
    async def enrich(
        self, families: tuple[SearchFamily, ...]
    ) -> TaskAnswer[tuple[FamilyFacts, ...]]: ...


class FailureAnalyst(Protocol):
    async def analyze(
        self, queries: tuple[str, ...], candidates: tuple[SearchFamily, ...]
    ) -> TaskAnswer[Diagnosis]: ...


@dataclass(frozen=True, slots=True)
class TaskProviders:
    intent: IntentParser
    judge: CandidateJudge
    enrichment: FamilyEnricher
    analyst: FailureAnalyst


class QueryReader(Protocol):
    async def read(self, query: str, catalog: CatalogMap) -> TaskAnswer[QueryReading]: ...


class CandidateSelector(Protocol):
    async def select(
        self, query: str, reading: QueryReading | None, cards: tuple[CandidateCard, ...]
    ) -> TaskAnswer[ModelSelection]: ...
