import gzip
import json
import os
import subprocess
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from uuid import NAMESPACE_URL, uuid4, uuid5
from zoneinfo import ZoneInfo

import httpx
from g3_stand import API, ROOT, command, journal_count, preflight, start
from v4_scoring import validate_labels

from app.domain.inference import JsonSchema

DATA = ROOT / "backend/data/evaluation"
OUTPUT = DATA / "v4-g3"
COMBINED = "4b43d988d9d024a5211d9f5294a5b3ad98ae5cb69010cb932a81e508652ebad2"
ORDER = [*(f"P{i:02d}" for i in range(1, 47)), "G3-owner-01"]


class StandUnavailable(RuntimeError):
    pass


def now() -> str:
    return datetime.now(ZoneInfo("Europe/Moscow")).isoformat(timespec="seconds")


def digest(value: bytes) -> str:
    return sha256(value).hexdigest()


def write(path: Path, data: JsonSchema) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    temporary.write_bytes(gzip.compress(encoded, mtime=0) if path.suffix == ".gz" else encoded)
    temporary.replace(path)


def fixture() -> tuple[list[JsonSchema], JsonSchema, JsonSchema]:
    manifest = json.loads((DATA / "v4-before/manifest.json").read_bytes())
    discovery = (ROOT / "backend/benchmarks/eval-set-unseen-v4.json").read_bytes()
    control = (DATA / "v4-controls/owner-g3.json").read_bytes()
    g0 = (DATA / "v4-before/discovery.json.gz").read_bytes()
    hashes = {
        "discovery": digest(discovery),
        "owner": digest(control),
        "combined": digest(discovery + b"\0" + control),
        "g0_discovery_archive": digest(g0),
    }
    assert hashes["discovery"] == manifest["label_sha256"]["discovery"]
    assert hashes["combined"] == COMBINED
    assert hashes["g0_discovery_archive"] == manifest["artifacts"]["discovery.json.gz"]["sha256"]
    labels = [*validate_labels(json.loads(discovery)), json.loads(control)]
    assert [label["id"] for label in labels] == ORDER
    return labels, manifest, hashes


def search(client: httpx.Client, label: JsonSchema, enabled: bool) -> JsonSchema:
    body = {
        "query": label["query"],
        "session_id": str(uuid5(NAMESPACE_URL, f"needle/v4/g3/{label['id']}")),
        "customer_id": None,
        "engine": "smart",
        "literal": False,
        "delivery": "final",
        "use_model": enabled,
    }
    started = perf_counter()
    try:
        response = client.post("evaluation/search", json=body)
    except httpx.TransportError as exc:
        raise StandUnavailable(str(exc)) from exc
    elapsed = round((perf_counter() - started) * 1000, 2)
    if response.is_server_error:
        raise StandUnavailable(f"HTTP {response.status_code}: {response.text[:1000]}")
    result = response.raise_for_status().json()
    assert all(result[key] == body[key] for key in ("session_id", "query", "engine"))
    trace = result["trace"]
    assert trace["customer_id"] is None and trace["segment"] == "smb" and not trace["literal"]
    steps = trace["repair_steps"]
    assert [s["step"] for s in steps] == ["detect", "rewrite", "retrieve", "check_fit", "verdict"]
    assert steps[0]["status"] in {"skip", "admit"}
    assert steps[-1]["status"] in {"retained", "accepted"}
    assert trace["model_calls"] == steps[1]["model_calls"] in {0, 1}
    if not enabled or steps[0]["status"] == "skip":
        assert trace["model_calls"] == 0
    if not enabled:
        assert trace["model_mode"] == "rules" and steps[0]["status"] == "skip"
    return {"request": body, "client_ms": elapsed, "response": result}


def attempt(
    client: httpx.Client,
    labels: list[JsonSchema],
    mode: str,
    provider: str,
    prior: JsonSchema | None,
) -> JsonSchema:
    tag = f"{mode}-{uuid4().hex}"
    namespace = f"needle-v4-g3-{tag}" if mode == "B" else ""
    path = OUTPUT / f"{tag}.partial.jsonl"
    state_path = OUTPUT / f"{tag}.attempt.json"
    record: JsonSchema = {
        "status": "starting",
        "started_at_msk": now(),
        "mode": mode,
        "cache_namespace": namespace,
        "responses": 0,
        "model_calls_in_received_responses": 0,
        "last_completed_id": None,
        "pending_id": None,
    }
    write(state_path, record)
    try:
        record["stand"] = stand = start(client, provider, namespace)
        if prior is not None:
            for field in ("image", "catalog", "threads"):
                assert stand[field] == prior["stand"][field], f"Changed paired setup: {field}"
        record["journal_before"] = journal_count()
        record["status"] = "running"
        with path.open("x") as output:
            for label in labels:
                record["pending_id"] = label["id"]
                write(state_path, record)
                sample = search(client, label, mode == "B")
                output.write(json.dumps({"id": label["id"], **sample}, ensure_ascii=False) + "\n")
                output.flush()
                os.fsync(output.fileno())
                record["responses"] += 1
                record["model_calls_in_received_responses"] += sample["response"]["trace"][
                    "model_calls"
                ]
                record["last_completed_id"] = label["id"]
                record["pending_id"] = None
                write(state_path, record)
        after = preflight(client, provider, namespace)
        assert stand == after, "Backend or catalog changed during pass"
        record["journal_after"] = journal_count()
        assert record["journal_before"] == record["journal_after"], "Search journal changed"
    except (Exception, KeyboardInterrupt) as exc:
        record.update(status="incomplete", error=str(exc), finished_at_msk=now())
        if record["pending_id"] is not None:
            record["pending_id_provider_calls"] = "unknown"
        write(state_path, record)
        raise
    archive = OUTPUT / f"{mode}.jsonl.gz"
    with archive.open("xb") as output_bytes:
        output_bytes.write(gzip.compress(path.read_bytes(), mtime=0))
    record.update(
        status="complete",
        finished_at_msk=now(),
        artifact=archive.name,
        sha256=digest(archive.read_bytes()),
    )
    write(OUTPUT / f"{mode}.json.gz", record)
    path.unlink()
    state_path.unlink()
    return record


def main() -> None:
    labels, _, hashes = fixture()
    protocol = command(
        "git",
        "log",
        "-1",
        "--format=%H",
        "--fixed-strings",
        "--grep=docs: preregister the synchronous repair comparison",
    )
    assert protocol
    rerun_protocol = command(
        "git",
        "log",
        "-1",
        "--format=%H",
        "--fixed-strings",
        "--grep=docs: register rerun after the rewrite cache failure",
    )
    assert rerun_protocol
    build_source = command("git", "rev-parse", f"{rerun_protocol}^")
    live_provider = os.environ["G3_LIVE_PROVIDER"]
    assert live_provider not in {"none", "auto", ""}
    OUTPUT.mkdir(exist_ok=True)
    assert not (OUTPUT / "B.json.gz").exists()
    with httpx.Client(base_url=f"{API}/", timeout=35, trust_env=False) as client:
        prior = None
        for mode in ("A", "B"):
            for retry in range(2):
                try:
                    prior = attempt(
                        client, labels, mode, "none" if mode == "A" else live_provider, prior
                    )
                    print(
                        f"{mode}: {prior['responses']} responses, {prior['model_calls_in_received_responses']} calls",
                        flush=True,
                    )
                    break
                except (
                    StandUnavailable,
                    subprocess.CalledProcessError,
                    subprocess.TimeoutExpired,
                    httpx.TransportError,
                ):
                    if retry:
                        raise
    write(
        OUTPUT / "inputs.json",
        {
            "date_msk": now()[:10],
            "sha256": hashes,
            "order": ORDER,
            "preregistration_commit": protocol,
            "rerun_protocol_commit": rerun_protocol,
            "collector_sources_sha256": {
                p.name: digest(p.read_bytes())
                for p in (Path(__file__), Path(__file__).with_name("g3_stand.py"))
            },
            "build_source_commit": build_source,
        },
    )


if __name__ == "__main__":
    main()
