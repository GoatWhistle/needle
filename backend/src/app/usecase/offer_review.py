from dataclasses import asdict, replace
from time import perf_counter

from app.domain.inference import JsonSchema
from app.domain.search import PlannedResults, ResultGroup
from app.usecase.buyer_context import BuyerContext
from app.usecase.category_evidence import scope_absence
from app.usecase.fill_trace import fill_trace
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import OfferReviewer
from app.usecase.license_selection import license_groups
from app.usecase.merchandising import Merchandising
from app.usecase.online_search import decide
from app.usecase.search_results import Group, Product, SearchResult


def reserve_plan(group: ResultGroup, shown: set[int]) -> ResultGroup:
    extra = tuple(
        p for p in group.candidates if p.id not in shown and p.verdict in {"exact", "substitute"}
    )[:8]
    return replace(group, families=extra, candidates=extra, unpriced=())


async def candidate_groups(
    result: SearchResult, display: Merchandising, uow: UnitOfWorkFactory, customer_id: int | None
) -> list[list[Product]]:
    groups = [
        [p for p in g.products if p.role in {"exact", "replacement", "unpriced"}]
        for g in result.groups
    ]
    shown = {p.family_id for g in result.groups for p in g.products}
    planned = tuple(reserve_plan(g, shown) for g in result.review_pool)
    if not any(g.families for g in planned):
        return groups
    intent = result.intent
    async with uow() as tx:
        customer = await tx.customers.demo_profile(customer_id) if customer_id is not None else None
        buyer = BuyerContext(customer, display.catalog)
        if any(g.license_checked for g in result.groups):
            reserve, _ = await license_groups(
                display,
                tx.view,
                planned,
                intent.constraints,
                intent.attributes,
                buyer,
                intent.family_id,
                lambda *args, **kwargs: None,
                False,
                intent.scopes,
                platform=intent.platform,
            )
        else:
            reserve = await display.groups(
                tx.view, PlannedResults(groups=planned), intent.attributes, buyer, intent.family_id
            )
    for candidates, spare in zip(groups, reserve, strict=True):
        candidates.extend(
            replace(p, role="exact" if p.verdict == "exact" else "replacement")
            for p in spare.products
            if p.available and p.verdict in {"exact", "substitute"}
        )
    return groups


def card(product: Product, display: Merchandising) -> JsonSchema:
    return {
        "id": product.family_id,
        "name": product.name,
        "offer": product.position_name,
        "category": product.category,
        "vendor": product.vendor,
        "description": display.catalog.families[product.family_id].description[:600],
        "price_kopecks": product.price_kopecks,
        "available": product.available,
        "attributes": product.attributes,
        "verified_conditions": [asdict(check) for check in product.constraint_checks],
    }


async def review_offers(
    result: SearchResult,
    reviewer: OfferReviewer | None,
    display: Merchandising,
    uow: UnitOfWorkFactory,
    customer_id: int | None,
    cache_only: bool,
) -> SearchResult:
    started = perf_counter()
    trace = dict(result.trace)
    steps = list(trace["steps"])

    def record(name: str, **detail: object) -> None:
        steps.append(
            {"name": name, "duration_ms": round((perf_counter() - started) * 1000, 2), **detail}
        )

    selection = None
    pools: list[list[Product]] = []
    if reviewer is None:
        record("candidate_judge", source="rules", reason="provider_failure", model_calls=0)
    else:
        pools = await candidate_groups(result, display, uow, customer_id)
        payload = {
            "query": result.query,
            "profile": {"customer_id": customer_id, "segment": trace["segment"]},
            "groups": [
                {
                    "label": group.label,
                    "initial": [p.family_id for p in group.products],
                    "offers": [card(p, display) for p in candidates],
                }
                for group, candidates in zip(result.groups, pools, strict=True)
            ],
        }
        if any(pools):
            selection = await decide(
                "candidate_judge", reviewer.select(payload), lambda ids: ids, record
            )
        else:
            record("candidate_judge", source="rules", reason="no_candidates", model_calls=0)
    trace.update(
        steps=steps,
        model_calls=trace["model_calls"] + steps[-1]["model_calls"],
        model_mode=("cache_only" if cache_only else "live") if reviewer else "rules",
        review_status="accepted" if selection is not None else steps[-1]["reason"],
    )
    if selection is None:
        return replace(result, trace=trace)
    assembling = perf_counter()
    groups: list[Group] = []
    for group, candidates, ids in zip(result.groups, pools, selection, strict=True):
        by_id = {p.family_id: p for p in candidates}
        picked = [by_id[i] for i in ids]
        requested = [p for p in group.products if p.role == "requested"] if picked else []
        groups.append(
            replace(
                group, products=requested + picked, shortfall=4 - sum(p.available for p in picked)
            )
        )
    shown = {p.family_id for g in groups for p in g.products}
    available = {
        p.family_id for g in groups for p in g.products if p.available and p.role != "requested"
    }
    blocks = result.blocks
    if any(g.products != old.products for g, old in zip(groups, result.groups, strict=True)):
        blocks = [b for b in result.blocks if b.kind in {"requested", "unverified"} and shown]
        blocks = [
            replace(b, products=[p for p in b.products if p.family_id not in shown]) for b in blocks
        ]
        blocks = [b for b in blocks if b.products]
        leads = [
            next(p for p in g.products if p.family_id in available)
            for g in groups
            if any(p.family_id in available for p in g.products)
        ]
        if leads and not result.intent.explicit_replacement:
            async with uow() as tx:
                rules = await tx.view.rules([p.category_id for p in leads])
                excluded = shown | {p.family_id for b in blocks for p in b.products}
                blocks.extend(
                    await display.recommendations(tx.view, leads, excluded, rules, result.intent)
                )
    trace.update(fill_trace(groups, baseline=False))
    for step in steps:
        if step["name"] == "assembly":
            step["name"] = "initial_assembly"
    steps.append(
        {
            "name": "assembly",
            "source": "rules",
            "available": len(available),
            "blocks": len(blocks),
            "duration_ms": round((perf_counter() - assembling) * 1000, 2),
        }
    )
    return replace(
        result,
        trace=trace,
        groups=groups,
        blocks=blocks,
        available_count=len(available),
        absence=scope_absence(
            result.intent,
            len(available),
            has_exact=any(p.role == "exact" for g in groups for p in g.products),
        ),
    )
