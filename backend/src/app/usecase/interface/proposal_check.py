from dataclasses import dataclass
from typing import Protocol

from app.domain.inference import JsonSchema
from app.domain.search_alias import SearchAlias


class ProposalCheck(Protocol):
    async def evaluate(self, alias: SearchAlias, queries: tuple[str, ...]) -> JsonSchema | None: ...


class CandidateProbe(Protocol):
    async def candidates(self, query: str) -> tuple[int, ...]: ...
    async def inspect_candidate(
        self, alias: SearchAlias, queries: tuple[str, ...]
    ) -> JsonSchema | None: ...


@dataclass(frozen=True, slots=True)
class AnalysisSummary:
    clusters: int
    checked: int
    created: int
