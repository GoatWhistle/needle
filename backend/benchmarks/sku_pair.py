from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import os
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING, cast
from uuid import uuid4

from app.domain.errors import ModelFailure
from app.domain.evaluation import Card, Reference, reference_first
from app.domain.inference import JsonSchema
from app.search_runtime import open_search
from app.usecase.interface.model import LanguageModel
from app.usecase.search import Search
from app.usecase.search_results import SearchResult

if TYPE_CHECKING:
    from app.domain.license_constraints import LicenseConstraints

BENCHMARKS = Path(__file__).resolve().parent


def load_suite(suite: str) -> list[JsonSchema]:
    if suite == "contract":
        contract = json.loads((BENCHMARKS / "sku-contract-v1.json").read_text())
        feed = BENCHMARKS.parent / "data" / "feed" / "catalog.xml.gz"
        if hashlib.sha256(feed.read_bytes()).hexdigest() != contract["feed_sha256"]:
            raise ValueError("The contract requires the pinned feed")
        return cast(list[JsonSchema], contract["cases"])
    return [
        dict(case, suite=name)
        for name in ("eval-set-v1.json", "eval-set-tasks-v1.json")
        for case in json.loads((BENCHMARKS / name).read_text())["cases"]
    ]


def expected_reference(row: JsonSchema, result: SearchResult) -> bool | None:
    if "reference" not in row:
        return None
    reference = row["reference"]
    cards = [
        Card(p.family_id, p.available, p.category_id, p.vendor_slug)
        for group in result.groups
        for p in group.products
    ]
    return reference_first(
        Reference(
            reference["kind"],
            frozenset(reference.get("family_ids", [])),
            reference.get("category_id"),
            reference.get("vendor_slug"),
        ),
        tuple(cards),
        first_category=result.first_category,
        category_vendor=result.category_vendor,
    )


def correct_parse(constraints: LicenseConstraints, row: JsonSchema) -> bool:
    purchase = tuple(item.mode for item in constraints.for_software().purchase)
    capacity = tuple((item.minimum, item.unit) for item in constraints.capacity)
    expected_capacity = () if row["minimum"] is None else ((row["minimum"], row["unit"]),)
    return purchase == (row["purchase"],) and capacity == expected_capacity


async def observe(
    engine: Search,
    row: JsonSchema,
    model: LanguageModel | None,
    timeout: float,
) -> JsonSchema:
    query = row["query"]
    started = perf_counter()
    model_info: JsonSchema = {"calls": 0, "ms": 0}
    if model is None:
        result = await engine.execute(query, uuid4(), log=False, use_model=False)
    else:
        from app.adapter.intent.license import decode_license_constraints, license_request

        model_info["calls"] = 1
        try:
            async with asyncio.timeout(timeout):
                completion = await model.complete(license_request(query))
            model_info["usage"] = asdict(completion.usage)
            parsed = decode_license_constraints(query, completion.output)
        except (ModelFailure, TimeoutError, ValueError) as exc:
            parsed = None
            model_info["fallback"] = type(exc).__name__
        model_info["ms"] = round((perf_counter() - started) * 1000, 2)
        result = await engine.execute(
            query,
            uuid4(),
            log=False,
            use_model=False,
            benchmark_constraints=parsed,
        )
    duration = (perf_counter() - started) * 1000
    exact = [p for g in result.groups for p in g.products if p.role == "exact"]
    shown = [p for g in result.groups for p in g.products if p.role in {"exact", "replacement"}]
    unverified = [
        p for block in result.blocks if block.kind == "unverified" for p in block.products
    ]
    step: JsonSchema = next(
        (s for s in result.trace["steps"] if s["name"] == "license_verification"), {}
    )
    constraints = getattr(result.intent, "constraints", None)
    parsed_correctly = None
    if constraints is not None and "expected" in row:
        parsed_correctly = correct_parse(constraints, row)
        if model is not None:
            model_info["extraction_correct"] = parsed is not None and correct_parse(parsed, row)
    positive = row.get("expected") == "verified"
    target_id = row.get("position_id")
    head = shown[0] if shown else None
    candidate_families = step.get("candidate_family_ids")
    in_pool = (
        row.get("family_id") in candidate_families
        if candidate_families is not None and "family_id" in row
        else None
    )
    expected_head = head is not None and head.position_id == target_id
    miss = None
    if positive and not expected_head:
        if parsed_correctly is False:
            miss = "parse"
        elif in_pool is False:
            miss = "family_retrieval"
        elif not any(p.position_id == target_id for p in shown):
            miss = "sku_selection"
        else:
            miss = "final_ranking"
    return {
        "id": row["id"],
        "query": query,
        "split": row.get("split"),
        "suite": row.get("suite"),
        "elapsed_ms": round(duration, 2),
        "model": model_info,
        "expected": row.get("expected"),
        "parse_ok": parsed_correctly,
        "target_in_pool": in_pool,
        "target_at_1": expected_head if positive else None,
        "miss": miss,
        "false_exact": row.get("expected") in {"mismatch", "unknown"}
        and any(p.position_id == target_id for p in exact),
        "reference_first": expected_reference(row, result),
        "shown": [p.position_id for p in shown],
        "unverified": [p.position_id for p in unverified],
        "head": head.position_id if head else None,
        "head_verified": bool(
            head
            and getattr(head, "constraint_checks", ())
            and all(check.state == "verified" for check in head.constraint_checks)
        ),
    }


async def run(args: argparse.Namespace) -> JsonSchema:
    model = None
    timeout = 0.0
    if args.mode == "model":
        from app.main import build_language_model
        from app.settings import load_settings

        settings = load_settings(os.environ)
        model = build_language_model(settings)
        if model is None:
            raise ValueError("Configure a language model before selecting --mode model")
        timeout = settings.language_timeout_s
    cases = load_suite(args.suite)
    try:
        async with open_search(os.environ["DATABASE_URL"]) as runtime:
            if runtime is None:
                raise RuntimeError("Seed the database before running the benchmark")
            for row in cases[:3]:
                await runtime.engine.execute(row["query"], uuid4(), log=False, use_model=False)
            samples = [
                [await observe(runtime.engine, row, model, timeout) for row in cases]
                for _ in range(args.repeats)
            ]
    finally:
        if model is not None and callable(close := getattr(model, "aclose", None)):
            await close()
    observations = samples[0]
    elapsed = sorted(row["elapsed_ms"] for sample in samples for row in sample)
    return {
        "mode": args.mode,
        "suite": args.suite,
        "repeats": args.repeats,
        "p95_ms": elapsed[math.ceil(len(elapsed) * 0.95) - 1],
        "summary": {
            key: {
                "passed": sum(row[key] is True for row in observations),
                "total": sum(row[key] is not None for row in observations),
            }
            for key in (
                "parse_ok",
                "target_in_pool",
                "target_at_1",
                "head_verified",
                "false_exact",
                "reference_first",
            )
        },
        "model_correct_parses": sum(
            row["model"].get("extraction_correct", False) for row in observations
        )
        if model
        else None,
        "model_calls": sum(row["model"]["calls"] for sample in samples for row in sample),
        "cases": observations,
    }


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("rules", "model"), default="rules")
    parser.add_argument("--suite", choices=("contract", "regressions"), default="contract")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    report = asyncio.run(run(args))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
