from typing import Self

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.repository.postgres.activity import PostgresJournal, PostgresModelCache, PostgresProposals
from app.repository.postgres.assortment import PostgresAssortment
from app.repository.postgres.catalog import PostgresCatalog
from app.repository.postgres.enrichment import PostgresEnrichment
from app.repository.postgres.seed import PostgresCustomers, PostgresLexicon, PostgresUpsell
from app.repository.postgres.view import PostgresView


class PostgresUnitOfWork:
    def __init__(self, pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]]) -> None:
        self.pool = pool
        self.conn: AsyncConnection[tuple[object, ...]]
        self.journal: PostgresJournal
        self.proposals: PostgresProposals
        self.cache: PostgresModelCache
        self.catalog: PostgresCatalog
        self.lexicon: PostgresLexicon
        self.upsell: PostgresUpsell
        self.customers: PostgresCustomers

    async def __aenter__(self) -> Self:
        self.conn = await self.pool.getconn()
        self.view = PostgresView(self.conn)
        self.enrichment = PostgresEnrichment(self.conn)
        self.journal = PostgresJournal(self.conn)
        self.assortment = PostgresAssortment(self.conn)
        self.proposals = PostgresProposals(self.conn)
        self.cache = PostgresModelCache(self.conn)
        self.catalog = PostgresCatalog(self.conn)
        self.lexicon = PostgresLexicon(self.conn)
        self.upsell = PostgresUpsell(self.conn)
        self.customers = PostgresCustomers(self.conn)
        return self

    async def commit(self) -> None:
        await self.conn.commit()

    async def __aexit__(self, *exc: object) -> None:
        try:
            await self.conn.rollback()
        finally:
            await self.pool.putconn(self.conn)
