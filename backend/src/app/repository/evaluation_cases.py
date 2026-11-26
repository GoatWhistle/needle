import json
from hashlib import sha256
from pathlib import Path

from app.domain.evaluation import Reference
from app.usecase.check_proposal import FROZEN_SHA256, EvaluationCase, EvaluationCases


def load_evaluation_cases(path: Path) -> EvaluationCases:
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != FROZEN_SHA256:
        raise ValueError("Evaluation set differs from its frozen SHA-256")
    cases = []
    for row in json.loads(raw)["cases"]:
        r = row["reference"]
        cases.append(
            EvaluationCase(
                row["id"],
                row["query"],
                Reference(
                    r["kind"], frozenset(r["family_ids"]), r["category_id"], r["vendor_slug"]
                ),
                frozenset(row["acceptable_family_ids"]),
            )
        )
    return EvaluationCases(digest, tuple(cases))
