from copy import deepcopy
from time import perf_counter
from typing import Protocol, cast
from uuid import NAMESPACE_URL, uuid5

import httpx
import psycopg
from fill_observations import Product, Result
from observations import Case
from rerank_pair import Item, Pair, reference_hit, reordered, reordered_trace, violations


class Scorer(Protocol):
    def score(self, query: str, documents: list[str]) -> list[float]: ...


def evaluate(
    case: Case, api: str, client: httpx.Client, db: psycopg.Connection, model: Scorer
) -> Pair:
    session = str(uuid5(NAMESPACE_URL, f"needle/evaluation/reranker/{case.id}"))
    response = client.post(
        api.rstrip("/") + "/evaluation/search",
        json={"query": case.query, "engine": "smart", "session_id": session},
    )
    response.raise_for_status()
    data = response.json()
    if (data["engine"], data["query"], data["session_id"]) != ("smart", case.query, session):
        raise ValueError(f"{case.id}: search response differs from request")
    if data["trace"]["model_calls"] != 0:
        raise ValueError(f"{case.id}: expected keyless search")
    primary = data["intent"]["family_id"]
    base = cast(Result, data)
    candidate = deepcopy(base)
    groups = [cast(list[Item], group["products"]) for group in base["groups"]]
    items = {
        p["position_id"]: p
        for group in groups
        for p in group[:4]
        if p["role"] in {"exact", "replacement"} and p["family_id"] != primary
    }
    descriptions = {
        pid: (fid, desc)
        for pid, fid, desc in db.execute(
            "SELECT id, family_id, description FROM position WHERE id = ANY(%s::int[])",
            (list(items),),
        )
    }
    documents = []
    for pid, item in items.items():
        if pid not in descriptions or descriptions[pid][0] != item["family_id"]:
            raise ValueError(f"{case.id}: displayed position {pid} differs from catalog")
        documents.append(
            "\n".join((item["name"], item["vendor"], item["category"], descriptions[pid][1]))
        )
    started = perf_counter()
    scores = dict(zip(items, model.score(case.query, documents), strict=True))
    scoring_ms = (perf_counter() - started) * 1000
    after = [reordered(group, primary, scores) for group in groups]
    detail: list[dict[str, object]] = []
    for original, ordered, target in zip(groups, after, candidate["groups"], strict=True):
        target["products"] = cast(list[Product], ordered)
        detail.append(
            {
                "label": target["label"],
                "category_id": target["category_id"],
                "before": [p["position_id"] for p in original],
                "after": [p["position_id"] for p in ordered],
                "families_before": [p["family_id"] for p in original],
                "families_after": [p["family_id"] for p in ordered],
                "roles": [p["role"] for p in original],
                "scores_by_position": {
                    p["position_id"]: scores[p["position_id"]]
                    for p in original
                    if p["position_id"] in scores
                },
            }
        )
    reordered_trace(candidate)
    category, vendor = data["first_category"], data["category_vendor"]
    return Pair(
        case.id,
        case.query,
        case.stratum,
        category,
        vendor,
        primary,
        reference_hit(case, groups, category, vendor),
        reference_hit(case, after, category, vendor),
        next((p["family_id"] for g in groups for p in g), None),
        next((p["family_id"] for g in after for p in g), None),
        scoring_ms,
        detail,
        violations(case, base),
        violations(case, candidate),
    )
