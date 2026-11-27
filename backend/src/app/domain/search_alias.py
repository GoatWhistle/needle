from dataclasses import dataclass, replace

from app.domain.catalog_identity import catalog_key
from app.domain.search import Intent, SearchCatalog


@dataclass(frozen=True, slots=True)
class SearchAlias:
    text: str
    family_id: int

    @property
    def key(self) -> str:
        return catalog_key(self.text)


def alias_intent(prior: Intent, family_id: int | None, catalog: SearchCatalog) -> Intent:
    family = catalog.families.get(family_id) if family_id is not None else None
    if family is None:
        return prior
    return replace(
        prior,
        family_id=family.id,
        vendor=family.vendor,
        category_id=family.category_id,
        confidence=1.0,
    )
