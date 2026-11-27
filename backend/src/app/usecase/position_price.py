from collections.abc import Sequence

from app.domain.catalog import available
from app.domain.license_constraints import PurchaseMode, purchase_fact
from app.usecase.dto import Position


def _purchase(position: Position) -> PurchaseMode | None:
    raw = position.source_attributes
    return purchase_fact(position.name, position.attributes if raw is None else raw)[0]


def minimum_price(position: Position, offers: Sequence[Position], software: bool) -> int | None:
    cheaper = [offer for offer in offers if available(offer) and offer.price < position.price]
    if software and cheaper:
        mode = _purchase(position)
        cheaper = [offer for offer in cheaper if mode is not None and _purchase(offer) == mode]
    return min((offer.price for offer in cheaper), default=None)
