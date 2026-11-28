import json
from hashlib import sha256
from pathlib import Path

from v4_scoring import validate_labels

from app.domain.inference import JsonSchema

BENCHMARKS = Path(__file__).resolve().parent
PATHS = {
    "tz": BENCHMARKS / "jargon-tz-v1.json",
    "organizer": BENCHMARKS / "eval-set-v1.json",
    "discovery": BENCHMARKS / "eval-set-unseen-v4.json",
    "original": BENCHMARKS / "eval-set-v1.json",
}
EXPECTED = {"tz": 7, "organizer": 10, "discovery": 46, "original": 64}
ORGANIZER = BENCHMARKS.parent.parent / "brief/sources/Выборка поисковых запросов.xlsx"


def source(path: Path) -> JsonSchema:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"Expected a JSON object in {path}")
    return data


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_labels(suite: str, root: Path = BENCHMARKS.parent.parent) -> list[JsonSchema]:
    path = root / "backend/benchmarks" / PATHS[suite].name
    data = source(path)
    if suite == "discovery":
        manifest = source(root / "backend/data/evaluation/v4-before/manifest.json")
        if digest(path) != manifest["label_sha256"]["discovery"]:
            raise ValueError("Discovery labels differ from the approved v4 manifest")
        labels = validate_labels(data)
    elif suite == "organizer":
        if (
            digest(root / "brief/sources" / ORGANIZER.name)
            != data["sources"]["organizer"]["sha256"]
        ):
            raise ValueError("Organizer source differs from the labelled worksheet")
        labels = [case for case in data["cases"] if case["stratum"] == "organizer"]
    else:
        labels = data["cases"]
    if len(labels) != EXPECTED[suite]:
        raise ValueError(f"Unexpected {suite} label count")
    return labels
