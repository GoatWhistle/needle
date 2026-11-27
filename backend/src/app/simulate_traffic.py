import argparse
import asyncio
import json
import os
from dataclasses import asdict
from pathlib import Path

from app.search_runtime import open_search
from app.usecase.synthetic_traffic import Formulation, SimulateTraffic, Visit


def scenarios(path: Path) -> list[Visit]:
    cases = {
        row["id"]: Formulation(row["id"], row["query"], frozenset(row["acceptable_family_ids"]))
        for row in json.loads(path.read_text())["cases"]
    }
    followups = {
        "variant-03": "organizer-01",
        "variant-28": "organizer-05",
        "variant-35": "organizer-07",
        "variant-41": "organizer-08",
    }
    visits = []
    for key, first in cases.items():
        steps = (first, cases[followups[key]]) if key in followups else (first,)
        for repetition in range(3 if key == "variant-35" else 1):
            visits.append(Visit(f"{key}/{repetition}", steps))
    return visits


async def main(cohort: str, source: Path) -> None:
    visits = scenarios(source)
    database = os.environ.get("DATABASE_URL")
    if not database:
        raise SystemExit("DATABASE_URL is required")
    async with open_search(database) as runtime:
        if runtime is None:
            raise RuntimeError("Search runtime unavailable")
        saved, counts = await SimulateTraffic(runtime.engine, runtime.engine.uow).execute(
            cohort, visits
        )
    print(
        json.dumps(
            {
                "cohort": cohort,
                "synthetic": True,
                "created": saved,
                "engines": {engine: asdict(value) for engine, value in counts.items()},
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Install paired synthetic search sessions from frozen formulations."
    )
    parser.add_argument("--cohort", default="demo-v1")
    parser.add_argument("--source", type=Path, default=Path("benchmarks/eval-set-v1.json"))
    args = parser.parse_args()
    if not args.cohort.strip():
        parser.error("--cohort must be nonempty")
    asyncio.run(main(args.cohort, args.source))
