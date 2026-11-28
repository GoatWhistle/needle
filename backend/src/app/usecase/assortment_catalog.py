from dataclasses import dataclass
from typing import Literal
from uuid import uuid4

from app.usecase.assortment_record import GapOutcome
from app.usecase.search import Search

type SuggestionReason = Literal[
    "named_product_outside_scope",
    "named_product_not_offered",
    "no_verified_offer_in_scope",
    "no_verified_offer_for_line",
    "matched_family",
    "no_evidence",
]


@dataclass(frozen=True, slots=True)
class CatalogSuggestion:
    outcome: GapOutcome
    reason: SuggestionReason
    scope: str | None = None
    name: str | None = None
    family_id: int | None = None


@dataclass(frozen=True, slots=True)
class FamilyChoice:
    id: int
    name: str
    vendor: str


class AssortmentCatalog:
    def __init__(self, search: Search) -> None:
        self.search = search

    async def check(self, query: str) -> CatalogSuggestion:
        result = await self.search.execute(query, uuid4(), log=False, use_model=False)
        if evidence := result.absence:
            reason: SuggestionReason
            if evidence.kind == "absent":
                reason = (
                    "named_product_not_offered"
                    if evidence.reason == "named_product_not_offered"
                    else "named_product_outside_scope"
                )
            else:
                reason = (
                    "no_verified_offer_for_line"
                    if evidence.reason == "no_verified_offer_for_line"
                    else "no_verified_offer_in_scope"
                )
            return CatalogSuggestion(
                "absent_in_feed" if evidence.kind == "absent" else "insufficient_data",
                reason,
                evidence.scope,
                evidence.name,
            )
        if result.intent.family_id is not None and (family := self.family(result.intent.family_id)):
            return CatalogSuggestion(
                "present", "matched_family", name=family.name, family_id=family.id
            )
        return CatalogSuggestion("insufficient_data", "no_evidence")

    def family(self, family_id: int) -> FamilyChoice | None:
        family = self.search.catalog.families.get(family_id)
        return FamilyChoice(family.id, family.name, family.vendor_name) if family else None

    def families(self, query: str) -> list[FamilyChoice]:
        words = query.casefold().split()
        matched = [
            FamilyChoice(f.id, f.name, f.vendor_name)
            for f in self.search.catalog.families.values()
            if all(word in f"{f.name} {f.vendor_name}".casefold() for word in words)
        ]
        return sorted(matched, key=lambda f: (f.name.casefold(), f.id))[:30]
