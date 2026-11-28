from collections import Counter, defaultdict
from dataclasses import replace

from app.domain.catalog import available
from app.domain.category_offer import offer_serves_scope
from app.domain.category_scope import ScopeMatch
from app.domain.license_constraints import (
    CheckState,
    ConstraintCheck,
    LicenseConstraints,
    check_license,
)
from app.domain.listed_capacity import listed_capacity
from app.domain.platform_intent import linux_platform_evidence
from app.domain.search import ResultGroup
from app.domain.supplier_selection import select_suppliers
from app.usecase.buyer_context import BuyerContext
from app.usecase.dto import LicenseOffer, Position
from app.usecase.interface.catalog_view import CatalogView
from app.usecase.merchandising import Merchandising
from app.usecase.online_search import Trace
from app.usecase.search_results import Block, Group

type CheckedOffer = tuple[LicenseOffer, tuple[ConstraintCheck, ...]]
type Checks = dict[int, CheckedOffer]


async def license_groups(
    display: Merchandising,
    view: CatalogView,
    planned: tuple[ResultGroup, ...],
    constraints: LicenseConstraints,
    attrs: tuple[str, ...],
    buyer: BuyerContext,
    primary_id: int | None,
    trace: Trace,
    diagnostics: bool,
    scopes: tuple[ScopeMatch, ...] = (),
    *,
    platform: str | None = None,
) -> tuple[list[Group], list[Block]]:
    catalog = display.catalog
    pools = [group.candidates or group.families for group in planned]
    ids = dict.fromkeys(candidate.id for pool in pools for candidate in pool)
    software = [id_ for id_ in ids if catalog.families[id_].product_type == "software"]
    scope_offers: dict[int, list[tuple[ScopeMatch, set[str]]]] = defaultdict(list)
    for match in scopes:
        scope = next((s for s in catalog.scopes if s.id == match.id), None)
        if scope:
            roles: dict[int, set[str]] = defaultdict(set)
            for cap in scope.capabilities:
                roles[cap.family_id].add(cap.role)
            for fid, family_roles in roles.items():
                scope_offers[fid].append((match, family_roles))
    named = {
        candidate.id
        for group, pool in zip(planned, pools, strict=True)
        for candidate in pool
        if candidate.id == primary_id
        or (group.named_vendor and catalog.families[candidate.id].vendor == group.named_vendor)
    }
    verified, unknown, counts = await _check_positions(
        view, software, constraints, scope_offers, platform, named
    )
    selected = []
    for group, pool in zip(planned, pools, strict=True):
        checked = (
            any(candidate.id in software for candidate in pool)
            or constraints.explicit
            or platform is not None
        )
        legacy = tuple(
            candidate
            for candidate in group.families
            if not constraints.explicit and platform is None and candidate.id not in software
        )
        ranked = tuple(
            candidate for candidate in pool if candidate.id in verified or candidate in legacy
        )
        families = (
            select_suppliers(
                ranked,
                catalog,
                group.named_vendor,
                prefer_three=group.prefer_three,
                fill_same_supplier=group.fill_same_supplier,
            )
            if checked
            else legacy
        )
        selected.append((replace(group, families=families), checked))

    main_ids = {candidate.id for group, _ in selected for candidate in group.families}
    pending = [id_ for id_ in ids if id_ in unknown and id_ not in verified][:4]
    detail_families = sorted(main_ids | set(pending))
    sku_ids = [
        sku for id_ in detail_families for sku in (verified.get(id_) or unknown.get(id_, {}))
    ]
    by_family: dict[int, list[Position]] = defaultdict(list)
    if detail_families:
        filter_ids = sku_ids if all(id_ in software for id_ in detail_families) else None
        for position in await view.positions(detail_families, position_ids=filter_ids):
            by_family[position.family_id].append(position)
    groups = []
    for group, checked in selected:
        cards = []
        for candidate in group.families:
            proofs = verified.get(candidate.id)
            offers = [
                p
                for p in by_family[candidate.id]
                if proofs is None or (p.id in proofs and _still_matches(p, proofs[p.id][0]))
            ]
            if offers:
                chosen = buyer.choose(offers, attrs)
                card = display.product(chosen, candidate.verdict, offers)
                cards.append(
                    replace(card, constraint_checks=proofs[chosen.id][1]) if proofs else card
                )
        if not cards and group.unpriced and not constraints.explicit and platform is None:
            fallback = await display.products(
                view,
                [r.id for r in group.unpriced],
                attrs,
                verdicts={r.id: r.verdict for r in group.unpriced},
                buyer=buyer,
            )
            cards = [product for product in fallback.values() if not product.available]
            group = replace(group, families=group.unpriced)
        groups.append(
            Group(
                label=group.label,
                category_id=group.category_id,
                shortfall=4 - sum(card.available for card in cards),
                products=buyer.order_group(group, cards, attrs, primary_id),
                vendor_fallback=group.vendor_fallback,
                license_checked=checked,
            )
        )
    unverified = []
    for id_ in pending:
        offers = [
            p
            for p in by_family[id_]
            if p.id in unknown[id_] and _still_matches(p, unknown[id_][p.id][0])
        ]
        if offers:
            chosen = buyer.choose(offers, attrs)
            card = display.product(chosen, "unverified")
            unverified.append(
                replace(
                    card,
                    constraint_checks=unknown[id_][chosen.id][1],
                    listed_capacity=listed_capacity(
                        chosen.name, chosen.source_attributes or chosen.attributes
                    ),
                )
            )
    detail = (
        {"candidate_family_ids": list(ids), "verified_family_ids": sorted(verified)}
        if diagnostics
        else {}
    )
    trace("license_verification", candidates=len(ids), **counts, **detail)
    return groups, [Block(kind="unverified", reason="", products=unverified)] if unverified else []


async def _check_positions(
    view: CatalogView,
    ids: list[int],
    constraints: LicenseConstraints,
    scopes: dict[int, list[tuple[ScopeMatch, set[str]]]],
    platform: str | None,
    named: set[int],
) -> tuple[dict[int, Checks], dict[int, Checks], Counter[str]]:
    verified: dict[int, Checks] = defaultdict(dict)
    unknown: dict[int, Checks] = defaultdict(dict)
    other_purchase: dict[int, Checks] = defaultdict(dict)
    implicit = not constraints.explicit
    counts: Counter[str] = Counter()
    requirements = constraints.for_software()
    attributes = (
        {position.id: position.attributes for position in await view.positions(ids)}
        if platform and ids
        else {}
    )
    for offer in await view.license_offers(ids) if ids else ():
        scoped = scopes.get(offer.family_id, [])
        if scoped and not any(
            offer_serves_scope(match, offer.name, roles) for match, roles in scoped
        ):
            counts["scope_mismatch"] += 1
            continue
        checks = check_license(requirements, offer.name, offer.attributes)
        if platform:
            evidence, documented = linux_platform_evidence(platform, attributes.get(offer.id, {}))
            checks = (
                *checks,
                ConstraintCheck(
                    "platform",
                    "verified" if evidence else "mismatch" if documented else "unknown",
                    evidence,
                    "feed" if evidence else None,
                ),
            )
        states = {check.state for check in checks}
        state: CheckState = (
            "mismatch" if "mismatch" in states else "unknown" if "unknown" in states else "verified"
        )
        counts[state] += 1
        if state == "verified":
            verified[offer.family_id][offer.id] = (offer, checks)
        elif state == "unknown":
            unknown[offer.family_id][offer.id] = (offer, checks)
        elif implicit and offer.family_id in named:
            rest = tuple(check for check in checks if check.field != "purchase")
            if all(check.state == "verified" for check in rest):
                other_purchase[offer.family_id][offer.id] = (offer, rest)
    for family_id, offers in other_purchase.items():
        if family_id not in verified and family_id not in unknown:
            verified[family_id] = offers
            counts["named_other_purchase"] += len(offers)
    return verified, unknown, counts


def _still_matches(position: Position, checked: LicenseOffer) -> bool:
    raw = position.source_attributes
    return (
        available(position)
        and position.name == checked.name
        and (position.attributes if raw is None else raw) == checked.attributes
    )
