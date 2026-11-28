from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from uuid import UUID

from app.domain.inference import JsonSchema
from app.repository.memory.refinements import MemoryRefinements
from app.usecase.dto import ModelAnswer, Recommendation, SearchRecord, StoredProposal


@dataclass(slots=True)
class MemoryJournal(MemoryRefinements):
    async def append(self, record: SearchRecord) -> None:
        if record.id in self.records:
            raise ValueError("Duplicate search identifier")
        self.records[record.id] = record

    async def get(self, id_: UUID) -> SearchRecord | None:
        return self.records.get(id_)

    async def since(self, start: datetime) -> list[SearchRecord]:
        return sorted(
            (r for r in self.records.values() if r.created_at >= start),
            key=lambda r: (r.created_at, r.id),
        )

    async def interact(self, id_: UUID, family_id: int, ordered: bool) -> bool:
        record = self.records.get(id_)
        if record is None or family_id not in record.shown_family_ids:
            return False
        self.records[id_] = replace(
            record, clicked_family_id=family_id, ordered=record.ordered or ordered
        )
        return True


@dataclass(slots=True)
class MemoryProposals:
    proposals: dict[int, StoredProposal] = field(default_factory=dict)

    analyzed_keys: set[tuple[bool, str]] = field(default_factory=set)

    async def get(self, id_: int) -> StoredProposal | None:
        return self.proposals.get(id_)

    history: list[tuple[bool, str, JsonSchema]] = field(default_factory=list)

    async def record_attempt(self, synthetic: bool, key: str, evidence: JsonSchema) -> None:
        self.history.append((synthetic, key, evidence))

    async def attempts(self, synthetic: bool) -> list[JsonSchema]:
        return [v for cohort, _, v in reversed(self.history) if cohort == synthetic]

    async def analyzed(self, synthetic: bool, key: str) -> bool:
        return (synthetic, key) in self.analyzed_keys

    async def add_analysis(self, proposal: Recommendation, key: str) -> bool:
        if await self.analyzed(proposal.synthetic, key):
            return False
        self.analyzed_keys.add((proposal.synthetic, key))
        await self.create(proposal)
        return True

    async def save_evidence(self, id_: int, evidence: JsonSchema) -> None:
        self.proposals[id_] = replace(self.proposals[id_], evidence=evidence)

    async def create(self, proposal: Recommendation) -> int:
        id_ = len(self.proposals) + 1
        self.proposals[id_] = StoredProposal(id=id_, status="pending", **asdict(proposal))
        return id_

    async def pending(self, synthetic: bool | None = None) -> list[StoredProposal]:
        return [
            p
            for p in self.proposals.values()
            if p.status == "pending" and (synthetic is None or synthetic == p.synthetic)
        ]

    async def decide(self, id_: int, accept: bool) -> bool:
        proposal = self.proposals.get(id_)
        if proposal is None or proposal.status != "pending":
            return False
        self.proposals[id_] = replace(proposal, status="accepted" if accept else "rejected")
        return True


@dataclass(slots=True)
class MemoryModelCache:
    answers: dict[tuple[str, str, str], ModelAnswer] = field(default_factory=dict)

    async def get(self, task: str, key: str, model: str) -> ModelAnswer | None:
        return self.answers.get((task, key, model))

    async def save(self, answer: ModelAnswer) -> None:
        self.answers.setdefault((answer.task, answer.input_key, answer.model), answer)
