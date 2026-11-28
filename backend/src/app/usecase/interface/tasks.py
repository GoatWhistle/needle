from dataclasses import dataclass
from typing import Literal, Protocol

from app.domain.inference import JsonSchema, Usage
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


@dataclass(frozen=True, slots=True)
class Rewrite:
    text: str
    scope_id: str | None
    family_id: int | None
    reason: str


class OfferReviewer(Protocol):
    async def select(self, payload: JsonSchema) -> TaskAnswer[list[list[int]]]: ...


class QueryRewriter(Protocol):
    async def rewrite(
        self,
        raw_query: str,
        preserved_constraints: Intent,
        scopes: tuple[str, ...],
        candidates: tuple[SearchFamily, ...],
    ) -> TaskAnswer[Rewrite | None]: ...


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
    rewriter: QueryRewriter | None = None
    reviewer: OfferReviewer | None = None
