from collections.abc import Iterable
from random import Random

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from app.usecase.dto import Catalog, Position, VectorRecord

COPY_FAMILY = """
COPY family (id, feed_group_id, name, vendor_id, category_id, product_type, popularity, margin)
FROM STDIN
"""
COPY_POSITION = """
COPY position (id, family_id, name, url, description, price, old_price, available,
               picture_url, attributes) FROM STDIN
"""
RESERVE = """
INSERT INTO seed_revision (component, digest) VALUES (%s, %s)
ON CONFLICT (component) DO NOTHING RETURNING digest
"""


class PostgresCatalog:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def reserve(self, component: str, digest: str) -> bool:
        async with self.conn.cursor() as cur:
            await cur.execute(RESERVE, (component, digest))
            if await cur.fetchone():
                return True
            await cur.execute("SELECT digest FROM seed_revision WHERE component = %s", (component,))
            if await cur.fetchone() != (digest,):
                raise ValueError(f"Installed {component} differs from supplied snapshot")
            return False

    async def save_catalog(self, catalog: Catalog) -> None:
        async with self.conn.cursor() as cur:
            async with cur.copy("COPY vendor (name, slug) FROM STDIN") as copy:
                for vendor in catalog.vendors:
                    await copy.write_row((vendor.name, vendor.slug))
            await cur.execute("SELECT slug, id FROM vendor")
            vendor_ids = {slug: id_ for slug, id_ in await cur.fetchall()}
            async with cur.copy("COPY category (id, name, parent_id) FROM STDIN") as copy:
                for category in catalog.categories:
                    await copy.write_row((category.id, category.name, category.parent_id))
            async with cur.copy(COPY_FAMILY) as copy:
                for f in catalog.families:
                    seed = Random(f"needle:{f.id}")
                    await copy.write_row(
                        (
                            f.id,
                            f.id if f.product_type == "software" else None,
                            f.name,
                            vendor_ids[f.vendor],
                            f.category_id,
                            f.product_type,
                            seed.random(),
                            seed.random(),
                        )
                    )

    async def add_positions(self, positions: Iterable[Position]) -> None:
        async with self.conn.cursor() as cur, cur.copy(COPY_POSITION) as copy:
            for p in positions:
                await copy.write_row(
                    (
                        p.id,
                        p.family_id,
                        p.name,
                        p.url,
                        p.description,
                        p.price,
                        p.old_price,
                        p.available,
                        p.picture_url,
                        Jsonb(p.attributes),
                    )
                )

    async def add_vectors(self, vectors: Iterable[VectorRecord]) -> None:
        async with (
            self.conn.cursor() as cur,
            cur.copy("COPY embedding (family_id, category_id, model, vector) FROM STDIN") as copy,
        ):
            for row in vectors:
                await copy.write_row((row.family_id, row.category_id, row.model, list(row.vector)))

    async def family_ids(self) -> set[int]:
        cur = await self.conn.execute("SELECT id FROM family")
        return {id_ for (id_,) in await cur.fetchall() if isinstance(id_, int)}

    async def category_ids(self) -> set[int]:
        cur = await self.conn.execute("SELECT id FROM category")
        return {id_ for (id_,) in await cur.fetchall() if isinstance(id_, int)}
