import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Literal, TypedDict, cast
from uuid import NAMESPACE_URL, uuid5

import httpx

from app.domain.evaluation import Card, Reference, ReferenceKind

Engine = Literal["smart", "baseline", "store"]
ApiEngine = Literal["smart", "baseline"]


class ReferenceInput(TypedDict):
    kind: ReferenceKind
    family_ids: list[int]
    category_id: int | None
    vendor_slug: str | None


class Clarification(TypedDict):
    category_id: int
    acceptable_family_ids: list[int]


class CaseInput(TypedDict):
    id: str
    query: str
    stratum: str
    reference: ReferenceInput
    acceptable_family_ids: list[int]


class StoreCard(TypedDict):
    rank: int
    title: str
    url: str
    family_id: int | None
    feed_available: bool | None


class StoreCase(TypedDict):
    id: str
    query: str
    status: str
    captured_at: str
    results: list[StoreCard]


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    query: str
    stratum: str
    reference: Reference
    acceptable: frozenset[int]
    clarifications: tuple[Clarification, ...]


@dataclass(frozen=True, slots=True)
class Inputs:
    cases: tuple[Case, ...]
    store: dict[str, StoreCase]
    eval_hash: str
    store_hash: str
    capture_date: str
    region: str


def read_inputs(eval_path: Path, store_path: Path) -> Inputs:
    source = eval_path.read_bytes()
    capture = store_path.read_bytes()
    eval_hash = sha256(source).hexdigest()
    raw_eval = json.loads(source)
    raw_store = json.loads(capture)
    if raw_store["eval_set_sha256"] != eval_hash:
        raise ValueError("store capture does not match the evaluation set SHA-256")
    cases = []
    for raw in raw_eval["cases"]:
        item = cast(CaseInput, raw)
        reference = item["reference"]
        cases.append(
            Case(
                item["id"],
                item["query"],
                item["stratum"],
                Reference(
                    reference["kind"],
                    frozenset(reference["family_ids"]),
                    reference["category_id"],
                    reference["vendor_slug"],
                ),
                frozenset(item["acceptable_family_ids"]),
                tuple(raw.get("clarification_groups", ())),
            )
        )
    store = {item["id"]: cast(StoreCase, item) for item in raw_store["cases"]}
    queries = {case.id: case.query for case in cases}
    if (
        not cases
        or len(queries) != len(cases)
        or len(store) != len(raw_store["cases"])
        or queries != {key: item["query"] for key, item in store.items()}
    ):
        raise ValueError("evaluation/capture cases must have unique IDs and identical queries")
    return Inputs(
        tuple(cases),
        store,
        eval_hash,
        sha256(capture).hexdigest(),
        raw_store["capture_date"],
        raw_store["region"],
    )


@dataclass(frozen=True, slots=True)
class Group:
    category_id: int | None
    label: str
    cards: tuple[Card, ...]
    shortfall: int


@dataclass(frozen=True, slots=True)
class Observation:
    status: str
    groups: tuple[Group, ...] = ()
    ambiguous: bool | None = None
    first_category: int | None = None
    category_vendor: str | None = None
    latency_ms: float | None = None
    trace_ms: float | None = None
    model_calls: int | None = None
    reported_available: int | None = None
    unmapped_cards: int = 0
    error: str | None = None
    model_steps: tuple[dict[str, object], ...] = ()
    model_mode: str | None = None

    @property
    def cards(self) -> tuple[Card, ...]:
        return tuple(card for group in self.groups for card in group.cards)


def store_observation(item: StoreCase) -> Observation:
    if item["status"] != "captured":
        return Observation(status=item["status"])
    results = sorted(item["results"], key=lambda row: row["rank"])
    cards = tuple(Card(row["family_id"], row["feed_available"]) for row in results)
    return Observation(
        "ok",
        (Group(None, "products", cards, 0),),
        unmapped_cards=sum(card.family_id is None for card in cards),
    )


class ApiCard(TypedDict):
    family_id: int
    available: bool
    category_id: int
    vendor_slug: str


class ApiGroup(TypedDict):
    category_id: int | None
    label: str
    products: list[ApiCard]
    shortfall: int


class Trace(TypedDict, total=False):
    steps: list[dict[str, object]]
    model_mode: str
    duration_ms: float
    model_calls: int


class Result(TypedDict):
    engine: str
    query: str
    session_id: str
    groups: list[ApiGroup]
    ambiguous: bool
    first_category: int | None
    category_vendor: str | None
    trace: Trace
    available_count: int


def fetch(client: httpx.Client, api: str, case: Case, engine: ApiEngine, run: int) -> Observation:
    session_id = str(uuid5(NAMESPACE_URL, f"needle/evaluation/{run}/{case.id}"))
    started = perf_counter()
    try:
        response = client.post(
            f"{api.rstrip('/')}/evaluation/search",
            json={"query": case.query, "engine": engine, "session_id": session_id},
        )
        elapsed = (perf_counter() - started) * 1000
        response.raise_for_status()
        result = cast(Result, response.json())
        if (result["engine"], result["query"], result["session_id"]) != (
            engine,
            case.query,
            session_id,
        ):
            raise ValueError("response engine, query or session does not match the request")
        groups = tuple(
            Group(
                group["category_id"],
                group["label"],
                tuple(
                    Card(
                        card["family_id"],
                        card["available"],
                        card["category_id"],
                        card["vendor_slug"],
                    )
                    for card in group["products"]
                ),
                group["shortfall"],
            )
            for group in result["groups"]
        )
        return Observation(
            "ok",
            groups,
            result["ambiguous"],
            result["first_category"],
            result["category_vendor"],
            elapsed,
            result["trace"].get("duration_ms"),
            result["trace"].get("model_calls"),
            result["available_count"],
            model_steps=tuple(s for s in result["trace"].get("steps", []) if "model_calls" in s),
            model_mode=result["trace"].get("model_mode"),
        )
    except httpx.HTTPStatusError as exc:
        return Observation("http_error", error=f"HTTP {exc.response.status_code}")
    except httpx.RequestError as exc:
        return Observation("request_error", error=f"{type(exc).__name__}: {exc}")
    except (KeyError, TypeError, ValueError) as exc:
        return Observation("response_error", error=f"{type(exc).__name__}: {exc}")
