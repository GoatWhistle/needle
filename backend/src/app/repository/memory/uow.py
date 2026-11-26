import asyncio
from collections.abc import Iterable
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Self

from app.repository.memory.activity import MemoryJournal, MemoryModelCache, MemoryProposals
from app.usecase.dto import Catalog, Customer, Position, Synonym, UpsellRule, VectorRecord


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
    terms: dict[str, Synonym] = field(default_factory=dict)

    async def add_catalog_terms(self, terms: Iterable[Synonym]) -> None:
        self.terms.update((t.normalized, t) for t in terms)


@dataclass(slots=True)
class MemoryUpsell:
    rules: list[UpsellRule] = field(default_factory=list)

    async def save(self, rules: Iterable[UpsellRule]) -> None:
        self.rules = list(rules)


@dataclass(slots=True)
class MemoryCustomers:
    profiles: list[Customer] = field(default_factory=list)

    async def save(self, customers: Iterable[Customer]) -> None:
        self.profiles = list(customers)


@dataclass(slots=True)
class MemoryState:
    cache: MemoryModelCache = field(default_factory=MemoryModelCache)
    proposals: MemoryProposals = field(default_factory=MemoryProposals)
    journal: MemoryJournal = field(default_factory=MemoryJournal)
    catalog: MemoryCatalog = field(default_factory=MemoryCatalog)
    lexicon: MemoryLexicon = field(default_factory=MemoryLexicon)
    upsell: MemoryUpsell = field(default_factory=MemoryUpsell)
    customers: MemoryCustomers = field(default_factory=MemoryCustomers)


class MemoryStore:
    def __init__(self) -> None:
        self.state = MemoryState()
        self.lock = asyncio.Lock()

    def transaction(self) -> "MemoryUnitOfWork":
        return MemoryUnitOfWork(self)


class MemoryUnitOfWork:
    def __init__(self, store: MemoryStore) -> None:
        self.store = store

    async def __aenter__(self) -> Self:
        await self.store.lock.acquire()
        self.state = deepcopy(self.store.state)
        return self

    @property
    def journal(self) -> MemoryJournal:
        return self.state.journal

    @property
    def proposals(self) -> MemoryProposals:
        return self.state.proposals

    @property
    def cache(self) -> MemoryModelCache:
        return self.state.cache

    @property
    def catalog(self) -> MemoryCatalog:
        return self.state.catalog

    @property
    def lexicon(self) -> MemoryLexicon:
        return self.state.lexicon

    @property
    def customers(self) -> MemoryCustomers:
        return self.state.customers

    @property
    def upsell(self) -> MemoryUpsell:
        return self.state.upsell

    async def commit(self) -> None:
        self.store.state = self.state

    async def __aexit__(self, *exc: object) -> None:
        self.store.lock.release()
