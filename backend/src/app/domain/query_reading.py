from dataclasses import dataclass

MAX_REWRITE_LENGTH = 256


@dataclass(frozen=True, slots=True)
class CatalogMap:
    scopes: tuple[tuple[str, tuple[str, ...]], ...]
    vendors: tuple[tuple[str, str], ...]
    categories: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class QueryReading:
    task: str | None = None
    vendor: str | None = None
    product: str | None = None
    rewrite: str = ""
    constraints: tuple[str, ...] = ()
    abstain: bool = False

    def validate(self, catalog: CatalogMap) -> None:
        if self.task is not None and not any(self.task == id_ for id_, _ in catalog.scopes):
            raise ValueError("Unknown catalog task")
        if self.vendor is not None and not any(self.vendor == id_ for id_, _ in catalog.vendors):
            raise ValueError("Unknown catalog vendor")
        if len(self.rewrite) > MAX_REWRITE_LENGTH:
            raise ValueError("Rewrite exceeds the query limit")
        if self.product is not None and len(self.product) > MAX_REWRITE_LENGTH:
            raise ValueError("Product reference exceeds the query limit")
        if len(self.constraints) > 8 or any(len(value) > 100 for value in self.constraints):
            raise ValueError("Too many constraints")
