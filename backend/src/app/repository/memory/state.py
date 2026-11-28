from collections.abc import Iterable
from dataclasses import dataclass, field

from app.repository.memory.activity import MemoryJournal, MemoryModelCache, MemoryProposals
from app.repository.memory.assortment import MemoryAssortment
from app.usecase.dto import (
    Catalog,
    Customer,
    Position,
    Synonym,
    UpsellRule,
    VectorRecord,
    VendorRelation,
)
from app.usecase.interface.enrichment import Enrichment


@dataclass(slots=True)
class MemoryCatalog:
    revisions: dict[str, str] = field(default_factory=dict)
    content: Catalog | None = None
    positions: dict[int, Position] = field(default_factory=dict)
    vectors: list[VectorRecord] = field(default_factory=list)

    async def reserve(self, component: str, digest: str) -> bool:
        if component in self.revisions:
            if self.revisions[component] != digest:
                raise ValueError(f"Installed {component} differs from supplied snapshot")
            return False
        self.revisions[component] = digest
        return True

    async def save_catalog(self, catalog: Catalog) -> None:
        self.content = catalog

    async def add_positions(self, positions: Iterable[Position]) -> None:
        self.positions.update((p.id, p) for p in positions)

    async def add_vectors(self, vectors: Iterable[VectorRecord]) -> None:
        self.vectors.extend(vectors)

    async def family_ids(self) -> set[int]:
        return {f.id for f in self.content.families} if self.content else set()

    async def category_ids(self) -> set[int]:
        return {c.id for c in self.content.categories} if self.content else set()


@dataclass(slots=True)
class MemoryLexicon:
    accepted: dict[str, int] = field(default_factory=dict)
    terms: dict[str, Synonym] = field(default_factory=dict)

    async def occupied_keys(self, keys: list[str]) -> set[str]:
        return {key for key in keys if key in self.terms or key in self.accepted}

    async def lock_review(self) -> None:
        return None

    async def add_accepted(self, alias: Synonym) -> bool:
        if (
            alias.family is None
            or alias.normalized in self.terms
            or alias.normalized in self.accepted
        ):
            return False
        self.terms[alias.normalized] = alias
        self.accepted[alias.normalized] = alias.family
        return True

    async def accepted_family(self, key: str) -> int | None:
        return self.accepted.get(key)

    async def revision(self) -> int:
        return len(self.accepted)

    async def add_catalog_terms(self, terms: Iterable[Synonym]) -> None:
        self.terms.update((t.normalized, t) for t in terms)


@dataclass(slots=True)
class MemoryUpsell:
    rules: list[UpsellRule] = field(default_factory=list)
    relations: list[VendorRelation] = field(default_factory=list)

    async def save(self, rules: Iterable[UpsellRule]) -> None:
        existing = {(rule.category_id, rule.needed_category_id): rule for rule in self.rules}
        for rule in rules:
            existing.setdefault((rule.category_id, rule.needed_category_id), rule)
        self.rules = list(existing.values())

    async def save_relations(self, relations: Iterable[VendorRelation]) -> None:
        existing = {(r.from_family_id, r.to_family_id, r.kind): r for r in self.relations}
        existing.update({(r.from_family_id, r.to_family_id, r.kind): r for r in relations})
        self.relations = sorted(existing.values(), key=lambda r: (r.from_family_id, r.to_family_id))


@dataclass(slots=True)
class MemoryCustomers:
    profiles: list[Customer] = field(default_factory=list)

    async def demo_profiles(self) -> list[Customer]:
        return sorted((p for p in self.profiles if p.synthetic), key=lambda p: p.id)

    async def demo_profile(self, id_: int) -> Customer | None:
        return next((p for p in self.profiles if p.synthetic and p.id == id_), None)

    async def save(self, customers: Iterable[Customer]) -> None:
        self.profiles = list(customers)


@dataclass(slots=True)
class MemoryState:
    assortment: MemoryAssortment = field(default_factory=MemoryAssortment)
    enrichments: dict[int, Enrichment] = field(default_factory=dict)
    cache: MemoryModelCache = field(default_factory=MemoryModelCache)
    proposals: MemoryProposals = field(default_factory=MemoryProposals)
    journal: MemoryJournal = field(default_factory=MemoryJournal)
    catalog: MemoryCatalog = field(default_factory=MemoryCatalog)
    lexicon: MemoryLexicon = field(default_factory=MemoryLexicon)
    upsell: MemoryUpsell = field(default_factory=MemoryUpsell)
    customers: MemoryCustomers = field(default_factory=MemoryCustomers)
