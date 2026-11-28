import json
import re
import subprocess
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Event

import httpx

from app.domain.inference import JsonSchema

_SERVICES = ("frontend", "backend", "postgres", "speech")
_UNIT_MIB = {"B": 2**-20, "KiB": 2**-10, "MiB": 1, "GiB": 2**10, "TiB": 2**20}
_CONFIG_KEYS = (
    "LANGUAGE_MODEL",
    "LANGUAGE_MODEL_CACHE_NAMESPACE",
    "LANGUAGE_MODEL_CACHE_ONLY",
    "LANGUAGE_MODEL_TIMEOUT_S",
    "REFINEMENT_DEADLINE_S",
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "SPEECH_RECOGNIZER",
)


def compose(path: Path, *args: str, env: dict[str, str] | None = None) -> str:
    return subprocess.check_output(
        ["docker", "compose", "--profile", "voice", *args],
        text=True,
        cwd=path,
        env=env,
        timeout=180,
    ).strip()


def validate_stand(path: Path, client: httpx.Client) -> dict[str, str]:
    status = client.get("model-status").raise_for_status().json()
    speech = client.get("speech/status").raise_for_status().json()
    if status["mode"] != "live" or not speech["available"]:
        raise ValueError("Expected a running stand with live model and ready speech")
    script = (
        "import json,os; "
        f"print(json.dumps({{key: os.environ.get(key) for key in {_CONFIG_KEYS!r}}}))"
    )
    values: dict[str, str] = json.loads(
        compose(path, "exec", "-T", "backend", "python", "-c", script)
    )
    if values["SPEECH_RECOGNIZER"] != "gigaam":
        raise ValueError("Expected GigaAM on the measured backend")
    if values["LANGUAGE_MODEL_CACHE_ONLY"] != "false":
        raise ValueError("Expected live model calls on cache misses")
    return values


def sample_usage(services: dict[str, str]) -> JsonSchema:
    command = ["docker", "stats", "--no-stream", "--no-trunc", "--format", "{{json .}}"]
    stats = subprocess.check_output(
        [*command, *services.values()],
        text=True,
        timeout=12,
    ).splitlines()
    by_id = {row["ID"]: row for line in stats if (row := json.loads(line))}
    usage = {}
    for service, id_ in services.items():
        row = by_id[id_]
        memory, _ = row["MemUsage"].split(" / ", 1)
        match = re.fullmatch(r"([\d.]+)([A-Za-z]+)", memory)
        if not match or match[2] not in _UNIT_MIB:
            raise ValueError(f"Unrecognized Docker memory size {memory!r}")
        usage[service] = {
            "cpu_cores": float(row["CPUPerc"].rstrip("%")) / 100,
            "memory_mib": float(match[1]) * _UNIT_MIB[match[2]],
        }
    return {
        "sampled_at": datetime.now(UTC).isoformat(),
        "services": usage,
        "cpu_cores": sum(s["cpu_cores"] for s in usage.values()),
        "memory_mib": sum(s["memory_mib"] for s in usage.values()),
    }


@contextmanager
def monitor(path: Path) -> Iterator[JsonSchema]:
    services = {name: compose(path, "ps", "-q", name) for name in _SERVICES}
    if not all(services.values()):
        raise ValueError("Missing Compose service for resource sampling")
    stopped = Event()
    samples: list[JsonSchema] = []
    result: JsonSchema = {"samples": samples}

    def poll() -> None:
        while True:
            samples.append(sample_usage(services))
            if stopped.wait(1):
                break

    with ThreadPoolExecutor(max_workers=1) as worker:
        pending = worker.submit(poll)
        try:
            yield result
        finally:
            stopped.set()
            pending.result()
    result.update(
        sample_count=len(samples),
        peak_cpu_cores=max(s["cpu_cores"] for s in samples),
        peak_memory_mib=max(s["memory_mib"] for s in samples),
        service_peaks={
            name: {
                field: max(s["services"][name][field] for s in samples)
                for field in ("cpu_cores", "memory_mib")
            }
            for name in _SERVICES
        },
    )
