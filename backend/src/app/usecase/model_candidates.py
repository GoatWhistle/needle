import json
from collections.abc import Iterable
from dataclasses import asdict, replace
from itertools import islice

from app.domain.catalog import available
from app.domain.model_selection import CandidateCard
from app.domain.search import Hit, PlannedResults, RankedFamily, SearchCatalog
from app.domain.supplier_selection import select_suppliers
from app.usecase.interface.catalog_view import CatalogView

CARD_LIMIT = 40
CARD_BUDGET_BYTES = 12_000


def rule_ids(planned: PlannedResults) -> tuple[int, ...]:
    return tuple(
        dict.fromkeys(
            row.id for group in planned.groups for row in (*group.families, *group.candidates)
        )
    )


def hit_ids(hits: Iterable[Hit]) -> Iterable[int]:
    return (hit.id for hit in hits if hit.kind == "family")


async def candidate_cards(
    ids: Iterable[int], catalog: SearchCatalog, view: CatalogView
) -> tuple[CandidateCard, ...]:
    bounded_ids = tuple(
        islice((i for i in dict.fromkeys(ids) if i in catalog.families), CARD_LIMIT)
    )
    prices: dict[int, int] = {}
    for offer in await view.positions(bounded_ids) if bounded_ids else ():
        if available(offer):
            fid = offer.family_id
            prices[fid] = min(offer.price, prices.get(fid, offer.price))
    cards = []
    budget = CARD_BUDGET_BYTES
    for id_ in bounded_ids:
        family = catalog.families[id_]
        card = CandidateCard(
            id_,
            family.name[:130],
            family.vendor_name[:60],
            family.category[:90],
            prices.get(id_),
            id_ in prices,
            " ".join(family.description.split())[:110],
        )
        budget -= (
            len(json.dumps(asdict(card), ensure_ascii=False, separators=(",", ":")).encode()) + 1
        )
        if budget < 0:
            break
        cards.append(card)
    return tuple(cards)


def prioritize(
    plan: PlannedResults,
    picks: tuple[int, ...],
    card_ids: set[int],
    catalog: SearchCatalog,
    *,
    guarded: bool,
    fill_ids: set[int],
) -> PlannedResults:
    groups = []
    for group in plan.groups:
        rules = {row.id: row for row in (*group.families, *group.candidates) if row.id in card_ids}
        ranked = [
            replace(rules[id_], score=float(len(picks) - index))
            if id_ in rules
            else RankedFamily(id=id_, verdict="substitute", score=float(len(picks) - index))
            for index, id_ in enumerate(picks)
            if id_ in rules or (not guarded and len(plan.groups) == 1)
        ]
        picked = {row.id for row in ranked}
        ranked.extend(row for id_, row in rules.items() if id_ not in picked and id_ in fill_ids)
        top = select_suppliers(
            ranked,
            catalog,
            group.named_vendor,
            prefer_three=group.prefer_three,
            fill_same_supplier=group.fill_same_supplier,
        )
        groups.append(
            replace(
                group,
                families=top,
                candidates=tuple(ranked),
                shortfall=4 - len(top),
                model_ordered=True,
            )
        )
    return replace(plan, groups=tuple(groups))
