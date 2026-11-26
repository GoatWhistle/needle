from collections import defaultdict
from dataclasses import dataclass

from app.usecase.interface.storage import UnitOfWorkFactory


@dataclass(frozen=True, slots=True)
class Facet:
    name: str
    values: list[str]


@dataclass(frozen=True, slots=True)
class Variant:
    id: int
    name: str
    price: float | None
    url: str | None
    attributes: dict[str, str]


@dataclass(frozen=True, slots=True)
class VariantPage:
    total: int
    facets: list[Facet]
    positions: list[Variant]


class FamilyVariants:
    def __init__(self, uow: UnitOfWorkFactory) -> None:
        self.uow = uow

    async def execute(
        self,
        family_id: int,
        attribute: str | None = None,
        value: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> VariantPage | None:
        if (attribute is None) != (value is None):
            raise ValueError("Provide both attribute and value")
        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError("Expected limit 1 to 100 and a non-negative offset")
        async with self.uow() as tx:
            rows = await tx.view.variant_inventory(family_id)
        if rows is None:
            return None
        facets: dict[str, set[str]] = defaultdict(set)
        positions = []
        total = 0
        for row in sorted(rows, key=lambda r: r.id):
            for name, values in row.attributes.items():
                facets[name].update(values)
            if attribute is not None and value not in row.attributes.get(attribute, []):
                continue
            if offset <= total < offset + limit:
                positions.append(
                    Variant(
                        row.id,
                        row.name,
                        row.price / 100 if row.price else None,
                        row.url or None,
                        {k: ", ".join(v) for k, v in row.attributes.items()},
                    )
                )
            total += 1
        return VariantPage(total, [Facet(k, sorted(facets[k])) for k in sorted(facets)], positions)
