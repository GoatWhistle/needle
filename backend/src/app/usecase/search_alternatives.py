import asyncio
from dataclasses import dataclass
from typing import Literal
from uuid import uuid4

from app.domain.license_constraints import parse_constraints
from app.domain.platform_intent import split_linux_condition
from app.usecase.search import Search

type AlternativeKind = Literal["platform", "purchase", "capacity", "category", "example"]


@dataclass(frozen=True, slots=True)
class SearchAlternative:
    kind: AlternativeKind
    query: str
    count: int | None = None


def relaxed_queries(query: str, platform: str | None) -> list[tuple[AlternativeKind, str]]:
    candidates: list[tuple[AlternativeKind, str]] = []
    constraints = parse_constraints(query)
    for family, sources in (
        ("capacity", (item.source for item in constraints.capacity)),
        ("purchase", (item.source for item in constraints.purchase)),
    ):
        for source in sources:
            if source:
                kind: AlternativeKind = "capacity" if family == "capacity" else "purchase"
                candidates.append((kind, " ".join(query.replace(source, " ", 1).split())))
    if platform and (condition := split_linux_condition(constraints.retrieval_query(query))):
        subject, _, _ = condition
        rest = query.replace(constraints.retrieval_query(query), subject, 1)
        if rest == query:
            parts = [item.source for item in constraints.capacity]
            parts.extend(item.source for item in constraints.purchase if item.source)
            rest = " ".join((subject, *parts))
        candidates.insert(0, ("platform", rest))
    return [(kind, text) for kind, text in candidates if text and text != query]


class SearchAlternatives:
    def __init__(self, search: Search) -> None:
        self.search = search

    async def _count(self, text: str, customer_id: int | None) -> int:
        result = await self.search.execute(
            text, uuid4(), customer_id=customer_id, use_model=False, log=False
        )
        return result.available_count

    async def execute(self, query: str, customer_id: int | None) -> list[SearchAlternative]:
        catalog = self.search.catalog
        trimmed = parse_constraints(query).retrieval_query(query) or query
        intent = await asyncio.to_thread(self.search.infer, trimmed, catalog)
        scope_ids = {scope.id for scope in intent.scopes}
        intended = [scope for scope in catalog.scopes if scope.id in scope_ids]
        hits = await asyncio.to_thread(self.search.lexical.search, intent.normalized, 32)
        category_ids = [
            *(i for scope in intended for i in scope.category_ids),
            *(hit.id for hit in hits if hit.kind == "category"),
            *(catalog.families[hit.id].category_id for hit in hits if hit.kind == "family"),
        ]
        categories = [
            SearchAlternative("category", catalog.categories[i].name)
            for i in dict.fromkeys(category_ids)
            if i in catalog.categories and catalog.categories[i].name.casefold() != query.casefold()
        ][:3]
        alternatives = []
        for kind, text in relaxed_queries(query, intent.platform):
            count = await self._count(text, customer_id)
            if count:
                alternatives.append(SearchAlternative(kind, text, count))
                break
        family_ids = [
            *(cap.family_id for scope in intended for cap in scope.capabilities),
            *(hit.id for hit in hits if hit.kind == "family"),
            *(cap.family_id for scope in catalog.scopes for cap in scope.capabilities),
        ]
        seen = {query.casefold(), *(a.query.casefold() for a in alternatives + categories)}
        examples = []
        for family_id in dict.fromkeys(family_ids):
            family = catalog.families.get(family_id)
            if not family or not family.available_count or family.name.casefold() in seen:
                continue
            seen.add(family.name.casefold())
            if await self._count(family.name, customer_id):
                examples.append(SearchAlternative("example", family.name))
            if len(examples) == 3:
                break
        return alternatives + categories + examples
