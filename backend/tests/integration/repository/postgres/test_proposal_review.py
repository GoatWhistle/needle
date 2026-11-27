import asyncio

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.domain.inference import JsonSchema
from app.domain.search_alias import SearchAlias
from app.repository.postgres.uow import PostgresUnitOfWork
from app.usecase.dto import Recommendation
from app.usecase.review_proposal import ReviewProposal


class Gate:
    async def evaluate(self, alias: SearchAlias, queries: tuple[str, ...]) -> JsonSchema:
        assert alias.family_id == 3 and queries == ("alias",)
        return {"dictionary_revision": 0}


def test_concurrent_proposal_queue_and_dictionary_install(database_url: str) -> None:
    async def scenario() -> None:
        pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
            database_url, min_size=1, max_size=3, open=False
        )
        async with pool:

            def transaction() -> PostgresUnitOfWork:
                return PostgresUnitOfWork(pool)

            async with pool.connection() as conn:
                await conn.execute("INSERT INTO category(id, name) VALUES (1, 'Category')")
                await conn.execute("INSERT INTO vendor(name, slug) VALUES ('Vendor', 'vendor')")
                await conn.execute("""
                    INSERT INTO family(id,name,vendor_id,category_id,product_type,popularity,margin)
                    VALUES (3,'Target',1,1,'software',0,0)""")
            proposal = Recommendation(
                kind="synonym",
                cause="not_found",
                queries=["alias"],
                search_count=2,
                evidence={"original": True},
                synonym_text="alias",
                family_id=3,
                synthetic=True,
            )

            async def queue() -> bool:
                async with transaction() as tx:
                    created = await tx.proposals.add_analysis(proposal, "alias")
                    await tx.commit()
                    return created

            assert sum(await asyncio.gather(queue(), queue())) == 1
            review = ReviewProposal(transaction, Gate())
            async with transaction() as tx:
                await tx.proposals.record_attempt(True, "alias", {"verdict": "rejected"})
                await tx.commit()
            assert await review.attempts(True) == [{"verdict": "rejected"}]
            assert not await review.attempts(False)
            assert not await review.pending(False)
            pending = await review.pending(True)
            assert len(pending) == 1
            id_ = pending[0].id
            results = await asyncio.gather(review.execute(id_, True), review.execute(id_, True))
            assert results[0] == results[1] and results[0].status == "accepted"
            assert results[0].evidence == {"original": True, "review": {"dictionary_revision": 0}}
            async with transaction() as tx:
                assert await tx.lexicon.accepted_family("alias") == 3
                assert await tx.lexicon.revision() > 0
                assert await tx.proposals.analyzed(True, "alias")
                assert not await tx.proposals.pending()

    asyncio.run(scenario())
