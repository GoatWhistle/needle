import gzip
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings


def test_runs_preserve_published_measurements_and_their_denominators() -> None:
    directory = Path(__file__).resolve().parents[3] / "data" / "evaluation"
    reports = [json.loads(path.read_text()) for path in directory.glob("run-*.json")]
    published = {report["run"]: report for report in reports}
    with TestClient(create_app(Settings())) as client:
        response = client.get("/api/v1/evaluation/runs")
    assert response.status_code == 200
    runs = response.json()
    historical = [run for run in runs if run["run"] in published]
    assert [run["run"] for run in historical] == sorted(published, reverse=True)
    for label, archive in (("J4", "jargon-v1-after"), ("V5", "plan-v5-after")):
        path = directory / archive / "original.json.gz"
        if path.is_file():
            run = next(run for run in runs if run["label"] == label)
            report = json.loads(gzip.decompress(path.read_bytes()))
            first = report["summary"]["first_family_relevant"]
            assert run["mode"] == "rules"
            assert run["engines"][0]["reference_first"] == {
                "numerator": first["correct"],
                "denominator": first["scored"],
            }
    for run in historical:
        report = published[run["run"]]
        assert {m["engine"] for m in run["engines"]} == set(report["engines"])
        for measurement in run["engines"]:
            actual = report["engines"][measurement["engine"]]["overall"]
            assert measurement["observed"] == actual["observed"]
            for key in ("reference_first", "precision_at_4", "four_available", "empty"):
                assert measurement[key] == {
                    "numerator": actual[key]["numerator"],
                    "denominator": actual[key]["denominator"],
                }
