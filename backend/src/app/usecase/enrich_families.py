import asyncio
import re
from collections import defaultdict
from collections.abc import Callable, Sequence
from itertools import batched

from app.domain.catalog import representative
from app.domain.catalog_identity import catalog_key
from app.domain.errors import ModelFailure
from app.domain.search import SearchCatalog, SearchFamily
from app.domain.upsell import compatibility_attributes
from app.usecase.dto import Position
from app.usecase.interface.enrichment import Enrichment
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import FamilyEnricher, FamilyFacts

PRIORITY = (
    "astralinux",
    "microsoft",
    "kaspersky",
    "kripto-pro",
    "anydesk",
    "cyberprotect",
    "npo-echelon",
    "webinar",
    "positive-technologies",
)
type ExtractCompatibility = Callable[[str], dict[str, list[str]]]


def extracted_family(f: SearchFamily) -> FamilyFacts:
    name = f.name
    aliases = re.findall(r"[«“]([^»”]+)[»”]", name)
    if name.casefold().startswith(f.vendor_name.casefold() + " "):
        aliases.append(name[len(f.vendor_name) :].strip())
    return FamilyFacts(
        f.id,
        f.category,
        tuple(sorted(set(f.attributes))),
        tuple(
            dict.fromkeys(
                a
                for a in aliases
                if len(catalog_key(a)) >= 4
                and catalog_key(a) != catalog_key(name)
                and not a.isdigit()
            )
        ),
    )


def offer_facts(position: Position, extract: ExtractCompatibility) -> dict[str, list[str]]:
    derived = extract(position.description)
    raw = compatibility_attributes(position.attributes)
    explicit = compatibility_attributes(derived)
    blocked = set(raw)
    for base in ("os", "platform"):
        version = base + "_version"
        if base in raw and explicit.get(base, {}).keys() != raw[base].keys():
            blocked.add(version)
        if version in raw and explicit.get(version, {}).keys() != raw[version].keys():
            blocked.add(base)
    return {
        label: values
        for label, values in derived.items()
        if (dims := compatibility_attributes({label: values})) and dims.keys().isdisjoint(blocked)
    }


def aliases_for(catalog: SearchCatalog, rows: Sequence[Enrichment]) -> dict[str, tuple[str, int]]:
    candidates: dict[str, dict[int, str]] = defaultdict(dict)
    for row in rows:
        for alias in row.synonyms:
            key = catalog_key(alias)
            if key:
                candidates[key][row.family_id] = alias
    reserved = {catalog_key(c.name) for c in catalog.categories.values()}
    for f in catalog.families.values():
        reserved.update((catalog_key(f.vendor_name), catalog_key(f.vendor), catalog_key(f.name)))
    return {
        key: (text, target)
        for key, targets in candidates.items()
        if len(targets) == 1 and key not in reserved
        for target, text in targets.items()
    }


class EnrichFamilies:
    def __init__(
        self,
        uow: UnitOfWorkFactory,
        extract: ExtractCompatibility,
        model: FamilyEnricher | None = None,
    ) -> None:
        self.uow = uow
        self.extract = extract
        self.model = model

    async def execute(self, batch_size: int = 16, concurrency: int = 2) -> int:
        if not 10 <= batch_size <= 20 or concurrency < 1:
            raise ValueError("Expected batch size 10 to 20 and positive concurrency")
        async with self.uow() as tx:
            catalog = await tx.view.documents()
            completed = await tx.enrichment.completed()
        pending = sorted(
            (f for f in catalog.families.values() if f.id not in completed),
            key=lambda f: (
                PRIORITY.index(f.vendor) if f.vendor in PRIORITY else len(PRIORITY),
                f.id,
            ),
        )
        batches = iter(batched(pending, batch_size))

        async def worker() -> None:
            for batch in batches:
                await self.batch(batch)

        async with asyncio.TaskGroup() as group:
            for _ in range(min(concurrency, len(pending))):
                group.create_task(worker())
        async with self.uow() as tx:
            rows = await tx.enrichment.rows()
            await tx.enrichment.publish_aliases(aliases_for(catalog, rows))
            await tx.commit()
        return len(pending)

    async def batch(self, families: tuple[SearchFamily, ...]) -> None:
        async with self.uow() as tx:
            positions = await tx.enrichment.raw_positions([f.id for f in families])
        by_family: dict[int, list[Position]] = defaultdict(list)
        for p in positions:
            by_family[p.family_id].append(p)
        facts: tuple[FamilyFacts, ...] | None = None
        origin = "feed-extractive-v1"
        if self.model:
            try:
                answer = await self.model.enrich(families)
            except ModelFailure:
                pass
            else:
                facts = answer.value
                origin = answer.usage.model
        if facts is None:
            facts = tuple(extracted_family(f) for f in families)
        if sorted(f.family_id for f in facts) != sorted(f.id for f in families):
            raise ValueError("Enrichment batch does not cover each family once")
        rows = []
        for fact in facts:
            offers = by_family[fact.family_id]
            source = representative(offers, ())
            derived = {p.id: extra for p in offers if (extra := offer_facts(p, self.extract))}
            rows.append(
                Enrichment(
                    fact.family_id,
                    source.id,
                    origin,
                    fact.purpose,
                    fact.attributes,
                    fact.synonyms,
                    derived,
                )
            )
        async with self.uow() as tx:
            await tx.enrichment.save(rows)
            await tx.commit()
