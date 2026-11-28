from collections.abc import Iterable

from psycopg import AsyncConnection
from psycopg.rows import class_row

from app.usecase.dto import Customer, Synonym, UpsellRule, VendorRelation

COPY_TERMS = """
COPY synonym (text, normalized, vendor_id, family_id, category_id, origin) FROM STDIN
"""


class PostgresLexicon:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def occupied_keys(self, keys: list[str]) -> set[str]:
        if not keys:
            return set()
        cur = await self.conn.execute(
            "SELECT normalized FROM synonym WHERE normalized = ANY(%s)", (keys,)
        )
        return {str(row[0]) for row in await cur.fetchall()}

    async def lock_review(self) -> None:
        await self.conn.execute("SELECT pg_advisory_xact_lock(hashtext('needle.proposal.review'))")

    async def add_accepted(self, alias: Synonym) -> bool:
        cur = await self.conn.execute(
            """
            INSERT INTO synonym (text, normalized, family_id, origin) VALUES (%s,%s,%s,'agent')
            ON CONFLICT (normalized) DO NOTHING""",
            (alias.text, alias.normalized, alias.family),
        )
        return cur.rowcount == 1

    async def accepted_family(self, key: str) -> int | None:
        row = await (
            await self.conn.execute(
                "SELECT family_id FROM synonym WHERE normalized = %s AND origin = 'agent'", (key,)
            )
        ).fetchone()
        return row[0] if row and isinstance(row[0], int) else None

    async def revision(self) -> int:
        row = await (
            await self.conn.execute(
                "SELECT coalesce(max(id), 0) FROM synonym WHERE origin = 'agent'"
            )
        ).fetchone()
        if row and isinstance(row[0], int):
            return row[0]
        raise RuntimeError("Missing dictionary revision")

    async def add_catalog_terms(self, terms: Iterable[Synonym]) -> None:
        cur = await self.conn.execute("SELECT slug, id FROM vendor")
        vendors = {slug: id_ for slug, id_ in await cur.fetchall()}
        async with self.conn.cursor() as cursor, cursor.copy(COPY_TERMS) as copy:
            for term in terms:
                await copy.write_row(
                    (
                        term.text,
                        term.normalized,
                        vendors[term.vendor] if term.vendor else None,
                        term.family,
                        term.category,
                        "catalog",
                    )
                )


class PostgresUpsell:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def save(self, rules: Iterable[UpsellRule]) -> None:
        rows = sorted(
            (rule.category_id, rule.needed_category_id, rule.reason, rule.origin) for rule in rules
        )
        async with self.conn.cursor() as cur:
            await cur.executemany(
                """
                INSERT INTO upsell_rule (category_id, needed_category_id, reason, origin)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (category_id, needed_category_id) DO NOTHING
                """,
                rows,
            )

    async def save_relations(self, relations: Iterable[VendorRelation]) -> None:
        rows = sorted(
            (r.from_family_id, r.to_family_id, r.kind, r.source_url, r.source_quote, r.source_title)
            for r in relations
        )
        async with self.conn.cursor() as cur:
            await cur.executemany(
                """
                INSERT INTO relation (
                    from_family_id, to_family_id, kind, source_url, source_quote, source_title
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (from_family_id, to_family_id, kind) DO UPDATE SET
                    source_url = EXCLUDED.source_url,
                    source_quote = EXCLUDED.source_quote,
                    source_title = EXCLUDED.source_title
                """,
                rows,
            )


PROFILES = """
SELECT id, name, segment, purchased_family_ids AS purchases, synthetic
FROM customer WHERE synthetic
"""


class PostgresCustomers:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def demo_profiles(self) -> list[Customer]:
        async with self.conn.cursor(row_factory=class_row(Customer)) as cur:
            await cur.execute(PROFILES + " ORDER BY id")
            return await cur.fetchall()

    async def demo_profile(self, id_: int) -> Customer | None:
        async with self.conn.cursor(row_factory=class_row(Customer)) as cur:
            await cur.execute(PROFILES + " AND id = %s", (id_,))
            return await cur.fetchone()

    async def save(self, customers: Iterable[Customer]) -> None:
        async with (
            self.conn.cursor() as cur,
            cur.copy(
                "COPY customer (id, name, segment, purchased_family_ids, synthetic) FROM STDIN"
            ) as copy,
        ):
            for customer in customers:
                await copy.write_row(
                    (
                        customer.id,
                        customer.name,
                        customer.segment,
                        list(customer.purchases),
                        customer.synthetic,
                    )
                )
