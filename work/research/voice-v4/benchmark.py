import argparse
import json
import platform
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime
from functools import partial
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from api import Response, search, transcribe
from resources import (
    ResourceCounters,
    counters,
    machine,
    native_counters,
    native_machine,
)
from scoring import SpeechScore, compare_search, latency, missed_brands, score

DIRECTORY = Path(__file__).resolve().parent
MANIFEST = DIRECTORY.parent / "voice-recording-queries.json"
MANIFEST_SHA256 = "9d673386a8357e8066d8dd26a6a98555c0f4164fa7f8fa205a44e4fd5383d012"
FIXTURE = (
    DIRECTORY.parents[2] / "speech" / "tests" / "fixtures" / "kaspersky-milena.wav"
)


@dataclass(frozen=True)
class Query:
    id: str
    spoken_query: str
    typed_query: str


def queries() -> list[Query]:
    content = MANIFEST.read_bytes()
    if sha256(content).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Voice manifest differs from the preregistered inputs")
    return [
        Query(case["id"], case["spoken_query"], case["typed_query"])
        for case in json.loads(content)["cases"]
    ]


def brand_spellings() -> dict[str, dict[str, list[str]]]:
    result: dict[str, dict[str, list[str]]] = {}
    for brand in json.loads((DIRECTORY / "brands.json").read_text(encoding="utf-8")):
        for identity in brand["ids"]:
            result.setdefault(identity, {})[brand["name"]] = brand["spellings"]
    return result


@dataclass(frozen=True)
class Observation:
    query: Query
    recognition: Response
    score: SpeechScore
    typed: dict[str, object]
    voice: dict[str, object] | None
    search_outcome: str
    missed_brands: list[str]
    speech_cpu_ms: float
    speech_rss_kib: int
    speech_peak_rss_kib: int | None
    cgroup_memory_bytes: int | None


def measure(
    client: httpx.Client,
    query: Query,
    clip: Path,
    read_counters: Callable[[], ResourceCounters],
    brands: dict[str, dict[str, list[str]]],
) -> Observation:
    before = read_counters()
    response = transcribe(client, clip)
    after = read_counters()
    cpu_delta = after.cpu_us - before.cpu_us
    if cpu_delta < 0:
        raise RuntimeError("Speech CPU counters reset during the evaluation")
    hypothesis = response.data.get("text")
    valid = (
        response.status == 200 and response.code is None and isinstance(hypothesis, str)
    )
    text = hypothesis if valid and isinstance(hypothesis, str) else ""
    raw = response.data.get("raw_text")
    typed = search(client, query.typed_query)
    voice = search(client, text) if text else None
    return Observation(
        query=query,
        recognition=response,
        score=score(query.spoken_query, text),
        typed=asdict(typed),
        voice=asdict(voice) if voice is not None else None,
        search_outcome=compare_search(typed, voice),
        missed_brands=missed_brands(query.id, raw, brands)
        if valid and isinstance(raw, str)
        else [],
        speech_cpu_ms=cpu_delta / 1_000,
        speech_rss_kib=max(before.rss_kib, after.rss_kib),
        speech_peak_rss_kib=after.peak_rss_kib,
        cgroup_memory_bytes=after.cgroup_memory_bytes,
    )


def summarize(observations: list[Observation]) -> dict[str, object]:
    word_errors = sum(row.score["word_errors"] for row in observations)
    words = sum(row.score["reference_words"] for row in observations)
    char_errors = sum(row.score["character_errors"] for row in observations)
    characters = sum(row.score["reference_characters"] for row in observations)
    outcomes = Counter(row.search_outcome for row in observations)
    recognized = [
        row
        for row in observations
        if row.recognition.status == 200 and not row.recognition.code
    ]
    return {
        "samples": len(observations),
        "wer": {"errors": word_errors, "reference": words, "rate": word_errors / words},
        "cer": {
            "errors": char_errors,
            "reference": characters,
            "rate": char_errors / characters,
        },
        "exact_count": sum(row.score["exact"] for row in observations),
        "recognized": len(recognized),
        "asr_failures": dict(
            Counter(
                row.recognition.code for row in observations if row.recognition.code
            )
        ),
        "search_outcomes": dict(outcomes),
        "same_family": outcomes["same_family"],
        "comparable_families": outcomes["same_family"] + outcomes["different_family"],
        "typed_search_failures": sum(bool(row.typed["code"]) for row in observations),
        "voice_search_failures": sum(
            bool(row.voice and row.voice["code"]) for row in observations
        ),
        "asr_client_ms": latency([row.recognition.client_ms for row in recognized]),
        "speech_cpu_ms": latency([row.speech_cpu_ms for row in recognized]),
        "max_sampled_rss_kib": max(row.speech_rss_kib for row in observations),
        "peak_rss_kib": max(
            (
                row.speech_peak_rss_kib
                for row in observations
                if row.speech_peak_rss_kib is not None
            ),
            default=None,
        ),
        "max_cgroup_memory_bytes": max(
            (
                row.cgroup_memory_bytes
                for row in observations
                if row.cgroup_memory_bytes is not None
            ),
            default=None,
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--sample", choices=["synthetic", "human"], required=True)
    parser.add_argument("--stand", choices=["provisional", "canonical"], required=True)
    speech = parser.add_mutually_exclusive_group(required=True)
    speech.add_argument("--speech-container")
    speech.add_argument("--speech-pid", type=int)
    parser.add_argument("--native-threads", type=int, default=2)
    parser.add_argument("--clips", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = urlsplit(args.base_url)
    if (
        base.scheme != "http"
        or base.hostname not in {"127.0.0.1", "localhost"}
        or base.username
    ):
        parser.error("--base-url must be an HTTP loopback origin")
    if args.speech_pid is not None and (
        platform.system() != "Darwin"
        or args.stand != "provisional"
        or min(args.speech_pid, args.native_threads) <= 0
    ):
        parser.error(
            "--speech-pid requires a positive PID and thread count on a provisional macOS stand"
        )
    cases = queries()
    clips = [args.clips / f"{case.id}.webm" for case in cases]
    missing = [clip.name for clip in clips if not clip.is_file()]
    if missing:
        parser.error(f"Missing voice inputs {', '.join(missing)}")

    brands = brand_spellings()
    read_counters: Callable[[], ResourceCounters]
    if args.speech_pid is None:
        metadata = machine(args.speech_container)
        read_counters = partial(counters, args.speech_container)
    else:
        metadata = native_machine(args.speech_pid, args.native_threads)
        read_counters = partial(native_counters, args.speech_pid)
    timestamp = datetime.now().astimezone().isoformat()
    with httpx.Client(base_url=args.base_url, timeout=15, trust_env=False) as client:
        warmup = transcribe(client, FIXTURE, "audio/wav")
        if warmup.status != 200 or warmup.code:
            raise RuntimeError(
                f"Speech warmup failed with {warmup.status} {warmup.code}"
            )
        observations = [
            measure(client, case, clip, read_counters, brands)
            for case, clip in zip(cases, clips, strict=True)
        ]
    result = {
        "timestamp": timestamp,
        "sample": args.sample,
        "stand": args.stand,
        "environment": metadata,
        "manifest_sha256": MANIFEST_SHA256,
        "summary": summarize(observations),
        "observations": [asdict(row) for row in observations],
    }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
