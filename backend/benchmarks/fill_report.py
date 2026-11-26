import json
import os
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TypedDict, cast

from fill_observations import ROLES, CaseAudit
from fill_response import Product
from observations import Inputs

from app.domain.evaluation import Ratio, ratio

RUN_ONE_START = b"<!-- evaluation:run-1:start -->"
RUN_ONE_END = b"<!-- evaluation:run-1:end -->"
START = b"<!-- evaluation:fill-e1b:start -->"
END = b"<!-- evaluation:fill-e1b:end -->"


class PreviousCard(TypedDict):
    family_id: int | None


class PreviousGroup(TypedDict):
    cards: list[PreviousCard]


class PreviousObservation(TypedDict):
    status: str
    groups: list[PreviousGroup]


class PreviousCase(TypedDict):
    id: str
    query: str
    engines: dict[str, PreviousObservation]


class PreviousRun(TypedDict):
    run: int
    eval_set_sha256: str
    store_sha256: str
    cases: list[PreviousCase]


@dataclass(frozen=True, slots=True)
class PreviousSummary:
    sha256: str
    filled: Ratio
    empty: Ratio


@dataclass(frozen=True, slots=True)
class Metrics:
    filled: Ratio
    empty: Ratio
    failed: Ratio
    priced_shortfall: Ratio
    errors: Ratio
    acceptable: Ratio
    compatibility: Ratio
    slots_by_role: dict[str, int]
    violations: Ratio


def read_previous(path: Path, inputs: Inputs) -> PreviousSummary:
    source = path.read_bytes()
    run = cast(PreviousRun, json.loads(source))
    expected = [(case.id, case.query) for case in inputs.cases]
    if (
        run["run"] != 1
        or run["eval_set_sha256"] != inputs.eval_hash
        or run["store_sha256"] != inputs.store_hash
        or [(case["id"], case["query"]) for case in run["cases"]] != expected
    ):
        raise ValueError("run 1 metadata differs from the frozen evaluation and store capture")
    filled = []
    empty = []
    for case in run["cases"]:
        result = case["engines"]["smart"]
        if result["status"] != "ok":
            raise ValueError("run 1 smart results must be present for the comparison")
        groups = result["groups"]
        filled.append(
            bool(groups)
            and all(
                len({card["family_id"] for card in group["cards"][:4]} - {None}) == 4
                for group in groups
            )
        )
        empty.append(not any(group["cards"] for group in groups))
    return PreviousSummary(
        sha256(source).hexdigest(), ratio(filled, len(expected)), ratio(empty, len(expected))
    )


def summarize(cases: list[CaseAudit]) -> Metrics:
    groups = [group for case in cases for group in case.groups]
    complements = [pair for group in groups for pair in group.complements]
    eligible = [case for case in cases if case.eligible]
    observed = [case for case in cases if case.status == "ok"]
    return Metrics(
        ratio((case.filled for case in cases), len(cases)),
        ratio((case.empty for case in observed), len(cases)),
        ratio((case.failed for case in observed), len(cases)),
        ratio((case.shortfall for case in observed), len(cases)),
        ratio((case.status != "ok" for case in cases), len(cases)),
        ratio((case.hit for case in eligible), len(eligible)),
        ratio((pair["verified"] is True for pair in complements), len(complements)),
        count_roles(product for group in groups for product in group.slots),
        ratio(
            (
                bool(case.violations or any(group.violations for group in case.groups))
                for case in observed
            ),
            len(cases),
        ),
    )


def count_roles(products: Iterable[Product]) -> dict[str, int]:
    slots = Counter(product["role"] for product in products)
    roles = {role: slots[role] for role in ROLES}
    roles["unknown"] = sum(count for role, count in slots.items() if role not in ROLES)
    return roles


def insert_evidence(existing: bytes, markdown: str) -> bytes:
    if START in existing or END in existing:
        raise ValueError("E1b has already been published or has incomplete evidence markers")
    if (
        existing.count(RUN_ONE_START) != 1
        or existing.count(RUN_ONE_END) != 1
        or existing.index(RUN_ONE_START) > existing.index(RUN_ONE_END)
    ):
        raise ValueError("evidence must contain intact run 1 markers")
    index = existing.index(RUN_ONE_END) + len(RUN_ONE_END)
    newline = b"\r\n" if existing[index:].startswith(b"\r\n") else b"\n"
    block = newline.join([b"", b"", START, markdown.encode().replace(b"\n", newline), END])
    return existing[:index] + block + existing[index:]


def publish(output: Path, summary: dict[str, object], evidence: Path, markdown: str) -> None:
    before = evidence.read_bytes()
    after = insert_evidence(before, markdown)
    output.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    with output.open("x", encoding="utf-8") as artifact:
        try:
            artifact.write(encoded)
            artifact.flush()
            with NamedTemporaryFile(dir=evidence.parent, delete=False) as pending:
                candidate = Path(pending.name)
                try:
                    pending.write(after)
                    pending.flush()
                    candidate.chmod(evidence.stat().st_mode)
                    if evidence.read_bytes() != before:
                        raise ValueError("evidence changed during publication")
                    os.replace(candidate, evidence)
                finally:
                    candidate.unlink(missing_ok=True)
        except (OSError, ValueError):
            output.unlink()
            raise


def build_summary(
    cases: list[CaseAudit],
    metrics: Metrics,
    previous: PreviousSummary,
    inputs: Inputs,
    started: str,
    completed: str,
) -> dict[str, object]:
    return {
        "schema_version": 1,
        "run": "fill-e1b",
        "started_at": started,
        "completed_at": completed,
        "engine": "smart",
        "eval_set_sha256": inputs.eval_hash,
        "store_sha256": inputs.store_hash,
        "store_capture_date": inputs.capture_date,
        "store_region": inputs.region,
        "run_1_smart": asdict(previous),
        "metrics": asdict(metrics),
        "cases": [case_detail(case) for case in cases],
    }


def case_detail(case: CaseAudit) -> dict[str, object]:
    return {
        "id": case.id,
        "query": case.query,
        "status": case.status,
        "acceptable_family_ids": sorted(case.acceptable),
        "violations": case.violations,
        "trace": case.trace,
        "error": case.error,
        "filled": case.filled,
        "empty": case.empty,
        "failed": case.failed,
        "priced_match_shortfall": case.shortfall,
        "acceptable_at_4": case.hit if case.eligible else None,
        "groups": [
            {**asdict(group), "slots_by_role": count_roles(group.slots)} for group in case.groups
        ],
    }
