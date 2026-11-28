from collections.abc import Iterable
from dataclasses import asdict
from time import perf_counter
from uuid import NAMESPACE_URL, uuid5

import httpx
from v4_scoring import is_priced

from app.domain.evaluation import Card, Reference, four_available, latency, precision_at_4
from app.domain.evaluation import reference_first as matches_reference
from app.domain.inference import JsonSchema


def legacy_score(label: JsonSchema, result: JsonSchema) -> JsonSchema:
    reference = label["reference"]
    products = tuple(p for group in result["groups"] for p in group["products"])
    cards = tuple(
        Card(p["family_id"], is_priced(p), p["category_id"], p["vendor_slug"]) for p in products
    )
    slots = tuple(
        card
        for card, product in zip(cards, products, strict=True)
        if product.get("role") != "requested"
    )
    priced_ids = {
        p["family_id"]
        for p in products
        if p.get("role") in {"exact", "replacement"} and is_priced(p)
    }
    return {
        "first_correct": matches_reference(
            Reference(
                reference["kind"],
                frozenset(reference["family_ids"]),
                reference["category_id"],
                reference["vendor_slug"],
            ),
            cards,
            first_category=result["first_category"],
            category_vendor=result["category_vendor"],
        ),
        "first_family_id": cards[0].family_id if cards else None,
        "generic_empty": not cards,
        "acceptable_slots": precision_at_4(slots, frozenset(label["acceptable_family_ids"])),
        "four_available": four_available(cards),
        "priced_matches": len(priced_ids),
    }


def request_search(
    client: httpx.Client,
    label: JsonSchema,
    *,
    pass_index: int,
    suite: str,
    live: bool,
) -> JsonSchema:
    path = "search" if live else "evaluation/search"
    identifier = label["id"]
    session = str(uuid5(NAMESPACE_URL, f"needle/v4/{suite}/{identifier}/{pass_index}"))
    started = perf_counter()
    response = client.post(
        path,
        json={
            "query": label["query"],
            "engine": "smart",
            "use_model": live,
            "session_id": session,
            "literal": False,
        },
    )
    elapsed_ms = (perf_counter() - started) * 1000
    result = response.raise_for_status().json()
    if (result["query"], result["session_id"], result["engine"]) != (
        label["query"],
        session,
        "smart",
    ):
        raise ValueError(f"Response identity mismatch: {identifier}")
    trace = result["trace"]
    if not live and (trace["model_mode"] != "rules" or trace["model_calls"] != 0):
        raise ValueError(f"Model used during rules evaluation: {identifier}")
    if live:
        stored = client.get(f"search/{result['search_id']}/trace").raise_for_status().json()
        if stored != trace:
            raise ValueError(f"Journal trace does not match the live response: {identifier}")
    return {"client_ms": round(elapsed_ms, 2), "response": result}


def summarize(rows: Iterable[JsonSchema]) -> JsonSchema:
    cases = tuple(rows)
    summary = {
        "latency_ms": asdict(
            latency(sample["client_ms"] for row in cases for sample in row["passes"])
        ),
        "cases": len(cases),
        "evaluated_first": sum(row["score"]["first_correct"] is not None for row in cases),
        "correct_first": sum(row["score"]["first_correct"] is True for row in cases),
        "generic_empty": sum(row["score"].get("generic_empty", False) for row in cases),
        "priced_four": sum(row["score"]["priced_matches"] >= 4 for row in cases),
    }
    if any("first_family_relevant" in row["score"] for row in cases):
        summary.update(
            first_family_relevant=sum(row["score"]["first_family_relevant"] for row in cases),
            first_role_and_license_correct=sum(
                row["score"]["first_role_and_license_correct"] for row in cases
            ),
        )
    return summary
