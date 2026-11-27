import re
from collections.abc import Iterable
from dataclasses import replace
from math import isfinite

from app.domain.assembly import CandidateVerdict
from app.domain.normalization import normalize
from app.domain.search import Intent, SearchFamily

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def supports_numbers(text: str, card: SearchFamily) -> bool:
    facts = " ".join((card.name, *card.attributes))
    known = {n.replace(",", ".") for n in _NUMBER.findall(facts)}
    return all(n.replace(",", ".") in known for n in _NUMBER.findall(text))


def grounded_intent(
    query: str, prior: Intent, proposed: Intent, cards: tuple[SearchFamily, ...]
) -> Intent | None:
    if not isfinite(proposed.confidence) or not 0 <= proposed.confidence <= 1:
        return None
    if not proposed.normalized.strip() or len(proposed.normalized) > 256:
        return None
    if len(proposed.attributes) > 32 or any(len(a) > 100 for a in proposed.attributes):
        return None
    rewrite = normalize(proposed.normalized)
    if not rewrite:
        return None
    if any(
        earlier is not None and later is not None and earlier != later
        for earlier, later in (
            (prior.vendor, proposed.vendor),
            (prior.category_id, proposed.category_id),
            (prior.family_id, proposed.family_id),
        )
    ):
        return None
    proposed = replace(
        proposed,
        vendor=prior.vendor if prior.vendor is not None else proposed.vendor,
        category_id=prior.category_id if prior.category_id is not None else proposed.category_id,
        family_id=prior.family_id if prior.family_id is not None else proposed.family_id,
    )
    previous = set(prior.normalized.split())
    for card in cards:
        if proposed.family_id is not None and proposed.family_id != card.id:
            continue
        if proposed.category_id is not None and proposed.category_id != card.category_id:
            continue
        if proposed.vendor is not None and proposed.vendor != card.vendor:
            continue
        if not supports_numbers(query, card) or not supports_numbers(proposed.normalized, card):
            continue
        evidence = normalize(
            " ".join(
                (card.name, card.vendor_name, card.category, card.description, *card.attributes)
            )
        )
        if not set(rewrite.split()) <= previous | set(evidence.split()):
            continue
        if not all(
            supports_numbers(a, card)
            and (a in prior.attributes or f" {normalize(a)} " in f" {evidence} ")
            for a in proposed.attributes
        ):
            continue
        return replace(
            proposed,
            normalized=rewrite,
            attributes=tuple(dict.fromkeys((*prior.attributes, *proposed.attributes))),
            vendor=card.vendor if proposed.family_id is not None else proposed.vendor,
            category_id=card.category_id
            if proposed.family_id is not None
            else proposed.category_id,
        )
    return None


def grounded_verdicts(
    query: str, cards: tuple[SearchFamily, ...], values: Iterable[tuple[int, CandidateVerdict]]
) -> dict[int, CandidateVerdict] | None:
    by_id = {card.id: card for card in cards}
    verdicts: dict[int, CandidateVerdict] = {}
    for fid, verdict in values:
        card = by_id.get(fid)
        if not card or fid in verdicts or verdict not in {"exact", "substitute", "irrelevant"}:
            return None
        if verdict == "exact" and not supports_numbers(query, card):
            return None
        verdicts[fid] = verdict
    return verdicts or None
