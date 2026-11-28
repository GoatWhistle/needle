from array import array
from collections.abc import Sequence

from psycopg import AsyncConnection
from psycopg.rows import class_row, scalar_row

from app.domain.search import SearchCatalog, SearchCategory, SearchFamily, Term
from app.usecase.dto import LicenseOffer, Position, UpsellRule, VectorRecord, VendorRelation
from app.usecase.interface.storefront_offer import StorefrontOffer
from app.usecase.interface.variant_inventory import VariantOffer

FAMILIES = """
WITH inventory AS (
    SELECT family_id, count(*) AS variant_count,
           bool_or(available AND price > 0 AND name ILIKE '%сервер%') AS server_edition,
           count(*) FILTER (WHERE available AND price > 0) AS available_count
    FROM position GROUP BY family_id
), representative AS (
    SELECT DISTINCT ON (family_id) family_id, description, attributes FROM position
    ORDER BY family_id, (available AND price > 0) DESC, id
)
SELECT f.id, f.name, v.slug AS vendor, v.name AS vendor_name,
       f.category_id, c.name AS category, f.product_type, r.description,
       ARRAY(SELECT DISTINCT item.value_text FROM jsonb_each(r.attributes) AS attr
             CROSS JOIN LATERAL jsonb_array_elements_text(attr.value) AS item(value_text)
             UNION SELECT jsonb_array_elements_text(f.attributes)
             UNION SELECT f.purpose WHERE f.purpose <> '' AND f.purpose <> c.name
             ORDER BY 1) AS attributes,
       i.variant_count, i.available_count, i.server_edition, f.popularity, f.margin
FROM family f JOIN vendor v ON v.id = f.vendor_id JOIN category c ON c.id = f.category_id
JOIN inventory i ON i.family_id = f.id JOIN representative r ON r.family_id = f.id ORDER BY f.id
"""
TERMS = """
SELECT s.normalized, s.text AS surface,
       CASE WHEN s.vendor_id IS NOT NULL THEN 'vendor'
            WHEN s.category_id IS NOT NULL THEN 'category' ELSE 'family' END AS kind,
       coalesce(v.slug, s.category_id::text, s.family_id::text) AS target
FROM synonym s LEFT JOIN vendor v ON v.id = s.vendor_id WHERE s.origin <> 'agent' ORDER BY s.id
"""
POSITIONS = """
SELECT p.id, p.family_id, p.name, p.url, p.description, p.price, p.old_price, p.available,
       p.picture_url, p.attributes AS source_attributes, p.attributes || coalesce(f.offer_compatibility -> p.id::text, '{}'::jsonb) AS attributes
FROM position p JOIN family f ON f.id = p.family_id
WHERE p.family_id = ANY(%s) AND (%s::bigint[] IS NULL OR p.id = ANY(%s))
ORDER BY p.family_id, p.id
"""
LICENSE_OFFERS = """
SELECT id, family_id, name, attributes FROM position
WHERE family_id = ANY(%s) AND available AND price > 0
ORDER BY family_id, id
"""
PROMOTIONS = """
SELECT p.family_id FROM position p JOIN family f ON f.id = p.family_id
WHERE f.category_id = ANY(%s) AND p.available AND p.old_price > p.price AND p.price > 0
GROUP BY p.family_id ORDER BY max((p.old_price - p.price)::numeric / p.old_price) DESC, p.family_id
LIMIT 4
"""


class PostgresView:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def storefront_offers(self) -> list[StorefrontOffer]:
        async with self.conn.cursor(row_factory=class_row(StorefrontOffer)) as cur:
            await cur.execute(
                """
                SELECT DISTINCT ON (family_id) family_id, price AS price_kopecks,
                       (available AND price > 0) AS available, picture_url, url,
                       coalesce(
                           min(price) FILTER (WHERE available AND price > 0) OVER family
                           <> max(price) FILTER (WHERE available AND price > 0) OVER family,
                           false
                       ) AS price_varies
                FROM position
                WINDOW family AS (PARTITION BY family_id)
                ORDER BY family_id, (available AND price > 0) DESC, price, id
                """
            )
            return await cur.fetchall()

    async def documents(self) -> SearchCatalog:
        async with self.conn.cursor(row_factory=class_row(SearchFamily)) as fs:
            await fs.execute(FAMILIES)
            families = {f.id: f async for f in fs}
        async with self.conn.cursor(row_factory=class_row(SearchCategory)) as cs:
            await cs.execute("SELECT id, name, parent_id FROM category ORDER BY id")
            categories = {c.id: c async for c in cs}
        async with self.conn.cursor(row_factory=class_row(Term)) as ts:
            await ts.execute(TERMS)
            terms = {t.normalized: t async for t in ts}
        return SearchCatalog(families, categories, terms)

    async def vectors(self, model: str) -> list[VectorRecord]:
        rows: list[VectorRecord] = []
        async with self.conn.cursor("catalog_vectors", row_factory=class_row(VectorRecord)) as cur:
            await cur.execute(
                """
                SELECT family_id, category_id, model, vector FROM embedding
                WHERE model = %s ORDER BY family_id, category_id
            """,
                (model,),
            )
            async for row in cur:
                rows.append(
                    VectorRecord(
                        family_id=row.family_id,
                        category_id=row.category_id,
                        model=row.model,
                        vector=array("f", row.vector),
                    )
                )
        return rows

    async def variant_inventory(self, family_id: int) -> list[VariantOffer] | None:
        async with self.conn.cursor(row_factory=class_row(VariantOffer)) as cur:
            await cur.execute(
                """
                SELECT p.id, p.name, p.price, p.url,
                       p.attributes || coalesce(f.offer_compatibility -> p.id::text, '{}'::jsonb) AS attributes
                FROM position p JOIN family f ON f.id = p.family_id WHERE p.family_id = %s
            """,
                (family_id,),
            )
            rows = await cur.fetchall()
        if rows:
            return rows
        family = await self.conn.execute("SELECT 1 FROM family WHERE id=%s", (family_id,))
        return [] if await family.fetchone() else None

    async def license_offers(self, ids: Sequence[int]) -> list[LicenseOffer]:
        async with self.conn.cursor(row_factory=class_row(LicenseOffer)) as cur:
            await cur.execute(LICENSE_OFFERS, (list(ids),))
            return await cur.fetchall()

    async def positions(
        self, ids: Sequence[int], *, position_ids: Sequence[int] | None = None
    ) -> list[Position]:
        wanted = None if position_ids is None else list(position_ids)
        async with self.conn.cursor(row_factory=class_row(Position)) as cur:
            await cur.execute(POSITIONS, (list(ids), wanted, wanted))
            return await cur.fetchall()

    async def rules(self, category_ids: Sequence[int]) -> list[UpsellRule]:
        async with self.conn.cursor(row_factory=class_row(UpsellRule)) as cur:
            await cur.execute(
                """
                SELECT category_id, needed_category_id, reason, origin FROM upsell_rule
                WHERE category_id = ANY(%s) ORDER BY category_id, needed_category_id
            """,
                (list(category_ids),),
            )
            return await cur.fetchall()

    async def relations(self, family_ids: Sequence[int]) -> list[VendorRelation]:
        async with self.conn.cursor(row_factory=class_row(VendorRelation)) as cur:
            await cur.execute(
                """
                SELECT from_family_id, to_family_id, kind, source_url,
                    coalesce(source_title, '') AS source_title,
                    coalesce(source_quote, '') AS source_quote
                FROM relation
                WHERE from_family_id = ANY(%s) AND kind = 'compatible'
                ORDER BY from_family_id, to_family_id
            """,
                (list(family_ids),),
            )
            return await cur.fetchall()

    async def promotions(self, category_ids: Sequence[int]) -> list[int]:
        async with self.conn.cursor(row_factory=scalar_row) as cur:
            await cur.execute(PROMOTIONS, (list(category_ids),))
            return [id_ for id_ in await cur.fetchall() if isinstance(id_, int)]
