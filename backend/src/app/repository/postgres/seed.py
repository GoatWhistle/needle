from collections.abc import Iterable

from psycopg import AsyncConnection

from app.usecase.dto import Customer, Synonym, UpsellRule

COPY_TERMS = """
COPY synonym (text, normalized, vendor_id, family_id, category_id, origin) FROM STDIN
"""


class PostgresLexicon:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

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
        async with (
            self.conn.cursor() as cur,
            cur.copy(
                "COPY upsell_rule (category_id, needed_category_id, reason, origin) FROM STDIN"
            ) as copy,
        ):
            for rule in rules:
                await copy.write_row(
                    (rule.category_id, rule.needed_category_id, rule.reason, rule.origin)
                )


class PostgresCustomers:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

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
