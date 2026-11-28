from app.domain.query_reading import CatalogMap
from app.domain.search import SearchCatalog


def catalog_map(catalog: SearchCatalog) -> CatalogMap:
    return CatalogMap(
        scopes=tuple((scope.id, scope.aliases[:6]) for scope in catalog.scopes),
        vendors=tuple(sorted({(f.vendor, f.vendor_name) for f in catalog.families.values()})),
        categories=tuple(
            sorted(c.name for c in catalog.categories.values() if c.parent_id is None)
        ),
    )
