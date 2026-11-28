from dataclasses import replace

from app.domain.catalog_identity import catalog_key
from app.domain.errors import DomainError
from app.domain.model_cost import model_cost_rub
from app.domain.search import SearchCatalog
from app.domain.search_alias import SearchAlias
from app.usecase.dto import StoredProposal, Synonym
from app.usecase.interface.proposal_check import ProposalCheck
from app.usecase.interface.storage import UnitOfWorkFactory


class ProposalNotFound(DomainError):
    code = "proposal_not_found"
    message = "Proposal not found"


class ProposalConflict(DomainError):
    code = "proposal_conflict"
    message = "Proposal cannot be applied to the current dictionary"


class ReviewProposal:
    def __init__(
        self, uow: UnitOfWorkFactory, gate: ProposalCheck, catalog: SearchCatalog | None = None
    ) -> None:
        self.uow = uow
        self.gate = gate
        self.catalog = catalog

    async def attempts(self, synthetic: bool) -> list[dict[str, object]]:
        async with self.uow() as tx:
            return await tx.proposals.attempts(synthetic)

    async def pending(self, synthetic: bool) -> list[StoredProposal]:
        async with self.uow() as tx:
            rows = await tx.proposals.pending(synthetic)
            occupied = await tx.lexicon.occupied_keys(
                [catalog_key(row.synonym_text) for row in rows if row.synonym_text]
            )
        results = []
        for row in rows:
            evidence = dict(row.evidence)
            if row.synonym_text and catalog_key(row.synonym_text) in occupied:
                evidence["dictionary_conflict"] = True
            diagnosis = evidence.get("diagnosis")
            if isinstance(diagnosis, dict):
                evidence["diagnosis"] = {**diagnosis, "cost_rub": model_cost_rub(diagnosis)}
            cases = (evidence.get("cluster") or {}).get("cases") or []
            if cases and self.catalog:
                case = cases[0]
                evidence["preview"] = {
                    "query": case["query"],
                    **{
                        side: [
                            self.catalog.families[i].name if i in self.catalog.families else str(i)
                            for i in case.get(side, [])
                        ]
                        for side in ("before", "after")
                    },
                }
            results.append(replace(row, evidence=evidence))
        return results

    def finished(self, proposal: StoredProposal | None, status: str) -> StoredProposal | None:
        if proposal is None:
            raise ProposalNotFound()
        if proposal.status == status:
            return proposal
        if proposal.status != "pending":
            raise ProposalConflict()
        return None

    async def execute(self, proposal_id: int, accept: bool) -> StoredProposal:
        status = "accepted" if accept else "rejected"
        async with self.uow() as tx:
            proposal = await tx.proposals.get(proposal_id)
        if proposal is None:
            raise ProposalNotFound()
        if finished := self.finished(proposal, status):
            return finished
        evidence = None
        alias = None
        if accept:
            if (
                proposal.kind != "synonym"
                or not proposal.synonym_text
                or proposal.family_id is None
            ):
                raise ProposalConflict()
            alias = SearchAlias(proposal.synonym_text, proposal.family_id)
            async with self.uow() as tx:
                if await tx.lexicon.occupied_keys([alias.key]):
                    if finished := self.finished(await tx.proposals.get(proposal_id), status):
                        return finished
                    raise ProposalConflict()
            evidence = await self.gate.evaluate(alias, tuple(proposal.queries))
        async with self.uow() as tx:
            await tx.lexicon.lock_review()
            if finished := self.finished(await tx.proposals.get(proposal_id), status):
                return finished
            if alias:
                if (
                    evidence is None
                    or evidence.get("dictionary_revision") != await tx.lexicon.revision()
                ):
                    raise ProposalConflict()
                added = await tx.lexicon.add_accepted(
                    Synonym(text=alias.text, normalized=alias.key, family=alias.family_id)
                )
                if not added:
                    raise ProposalConflict()
                await tx.proposals.save_evidence(
                    proposal_id, {**proposal.evidence, "review": evidence}
                )
            if not await tx.proposals.decide(proposal_id, accept):
                raise ProposalConflict()
            result = await tx.proposals.get(proposal_id)
            if result is None:
                raise ProposalNotFound()
            await tx.commit()
        return result
