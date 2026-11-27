import asyncio
from dataclasses import replace
from pathlib import Path

import pytest

from app.adapter.enrichment.snapshot import read_snapshot, write_snapshot
from app.domain.errors import ModelFailure
from app.domain.inference import Usage
from app.domain.search import SearchFamily
from app.repository.memory.uow import MemoryStore
from app.usecase.dto import Catalog, Category, Family, Position, Vendor
from app.usecase.enrich_families import EnrichFamilies, extracted_family
from app.usecase.import_enrichment import ImportEnrichment
from app.usecase.interface.tasks import FamilyFacts, TaskAnswer


def catalog() -> MemoryStore:
    vendors = (Vendor(slug="others", name="Other"), Vendor(slug="astralinux", name="Astra"))
    families = tuple(
        Family(
            id=i,
            vendor=vendors[int(i >= 12)].slug,
            category_id=1,
            product_type="software",
            name=f"Other «Alias {i}»",
        )
        for i in range(25)
    )
    store = MemoryStore()
    store.state.catalog.revisions["catalog"] = "feed"
    store.state.catalog.content = Catalog(
        vendors=vendors,
        families=families,
        hardware_families={},
        categories=(Category(id=1, parent_id=None, name="Tools"),),
    )
    for f in families:
        pos = Position(
            id=100 + f.id,
            family_id=f.id,
            name=f.name,
            price=100,
            old_price=0,
            url=f"/{f.id}",
            description="os=Linux",
            available=True,
            picture_url=None,
            attributes={"Поддерживаемые ОС": ["Windows"]} if f.id == 0 else {"ОС": ["Нет данных"]},
        )
        store.state.catalog.positions[pos.id] = pos
    store.state.catalog.positions[300] = replace(
        store.state.catalog.positions[101], id=300, description="no compatibility"
    )
    return store


def extract(description: str) -> dict[str, list[str]]:
    return {"ОС": ["Linux"]} if description == "os=Linux" else {}


class Model:
    def __init__(self, *, fail_second: bool = False, offline: bool = False) -> None:
        self.calls: list[tuple[int, ...]] = []
        self.active = self.peak = 0
        self.fail_second = fail_second
        self.offline = offline

    async def enrich(
        self, families: tuple[SearchFamily, ...]
    ) -> TaskAnswer[tuple[FamilyFacts, ...]]:
        self.calls.append(tuple(f.id for f in families))
        self.active += 1
        self.peak = max(self.peak, self.active)
        await asyncio.sleep(0)
        self.active -= 1
        if self.offline:
            raise ModelFailure()
        if self.fail_second and len(self.calls) == 2:
            raise RuntimeError("Interrupted")
        rows = tuple(
            replace(extracted_family(f), synonyms=("shared", str(f.name) + " alias"))
            for f in families
        )
        return TaskAnswer(rows, Usage("fake"), False)


def test_priority_resume_concurrency_and_alias_collisions() -> None:
    store = catalog()
    interrupted = Model(fail_second=True)
    with pytest.raises(ExceptionGroup, match="TaskGroup"):
        asyncio.run(EnrichFamilies(store.transaction, extract, interrupted).execute(10, 1))
    assert len(store.state.enrichments) == 10
    assert interrupted.calls[0] == tuple(range(12, 22))
    resumed = Model()
    runner = EnrichFamilies(store.transaction, extract, resumed)
    assert asyncio.run(runner.execute(10, 2)) == 15
    assert resumed.peak == 2
    assert asyncio.run(runner.execute()) == 0
    assert len(resumed.calls) == 2
    assert "shared" not in store.state.lexicon.terms
    assert store.state.lexicon.terms["other alias 0 alias"].family == 0
    assert all(row.enriched_by == "fake" for row in store.state.enrichments.values())


def test_snapshot_roundtrip_and_offer_bound_raw_precedence(tmp_path: Path) -> None:
    store = catalog()
    runner = EnrichFamilies(store.transaction, extract, Model(offline=True))
    asyncio.run(runner.execute())
    rows = list(store.state.enrichments.values())
    assert all(row.enriched_by == "feed-extractive-v1" for row in rows)
    path = tmp_path / "catalog-v1.json.gz"
    write_snapshot(path, rows, "feed")
    first = path.read_bytes()
    write_snapshot(path, rows[::-1], "feed")
    assert path.read_bytes() == first
    with pytest.raises(ValueError, match="feed"):
        read_snapshot(path, "different-feed")
    digest, rows = read_snapshot(path, "feed")
    fresh = catalog()
    installer = ImportEnrichment(fresh.transaction, extract)
    forged = replace(rows[0], offers={101: {"ОС": ["Linux"]}})
    with pytest.raises(ValueError, match="outside"):
        asyncio.run(installer.execute([forged, *rows[1:]], digest, "feed"))
    forged = replace(rows[0], offers={100: {"ОС": ["Linux"]}})
    with pytest.raises(ValueError, match="source"):
        asyncio.run(installer.execute([forged, *rows[1:]], digest, "feed"))
    assert not fresh.state.enrichments
    assert asyncio.run(installer.execute(rows, digest, "feed"))
    assert not asyncio.run(installer.execute(rows, digest, "feed"))

    async def check_positions() -> None:
        async with fresh.transaction() as tx:
            positions = {p.id: p for p in await tx.view.positions((0, 1))}
            assert positions[100].attributes == {"Поддерживаемые ОС": ["Windows"]}
            assert positions[101].attributes == {"ОС": ["Linux"]}
            assert positions[300].attributes == {"ОС": ["Нет данных"]}
            assert (await tx.enrichment.raw_offers([101]))[0].attributes == {"ОС": ["Нет данных"]}

    asyncio.run(check_positions())
