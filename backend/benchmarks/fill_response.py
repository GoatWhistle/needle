from typing import TypedDict


class Compatibility(TypedDict):
    source_family_id: int
    source_position_id: int
    target_family_id: int
    target_position_id: int
    rule_reason: str
    matched: dict[str, list[str]]


class TraceCard(TypedDict):
    family_id: int
    position_id: int
    role: str | None
    compatibility: Compatibility | None


class ComplementAudit(TypedDict):
    slot: int
    family_id: int
    position_id: int
    compatibility: Compatibility | None
    trace_product: TraceCard | None
    verified: bool


class Product(TraceCard):
    price_kopecks: int
    available: bool


class Group(TypedDict):
    label: str
    category_id: int | None
    products: list[Product]


class TraceGroup(TypedDict):
    label: str
    category_id: int | None
    products: list[TraceCard]


class Trace(TypedDict, total=False):
    top_four: list[TraceGroup]
    model_calls: int


class Result(TypedDict):
    engine: str
    query: str
    session_id: str
    groups: list[Group]
    trace: Trace
