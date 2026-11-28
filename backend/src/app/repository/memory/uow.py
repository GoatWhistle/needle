import asyncio
from copy import deepcopy
from typing import Self

from app.repository.memory.activity import MemoryJournal, MemoryModelCache, MemoryProposals
from app.repository.memory.assortment import MemoryAssortment
from app.repository.memory.enrichment import MemoryEnrichment
from app.repository.memory.state import (
    MemoryCatalog,
    MemoryCustomers,
    MemoryLexicon,
    MemoryState,
    MemoryUpsell,
)
from app.repository.memory.view import MemoryView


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
    def assortment(self) -> MemoryAssortment:
        return self.state.assortment

    @property
    def enrichment(self) -> MemoryEnrichment:
        return MemoryEnrichment(self.state)

    @property
    def view(self) -> MemoryView:
        return MemoryView(self.state)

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
