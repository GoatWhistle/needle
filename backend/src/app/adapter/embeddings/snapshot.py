import gzip
import hashlib
import json
import struct
from collections.abc import Iterator
from pathlib import Path

RECORD = struct.Struct("<Bq1024e")
KINDS = ("family", "category")
MODEL = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"


def model_directory(cache: Path) -> Path:
    return cache / ("models--" + MODEL.replace("/", "--")) / "snapshots" / REVISION


def checksum(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def iter_snapshot(directory: Path, feed_path: Path) -> Iterator[tuple[str, int, list[float]]]:
    manifest = json.loads((directory / "manifest.json").read_text())
    if (manifest["model"], manifest["revision"], manifest["format"]) != (
        MODEL,
        REVISION,
        "le-u8-kind-i64-id-1024-f16-v1",
    ):
        raise ValueError("Unsupported embedding snapshot")
    if checksum(feed_path) != manifest["feed_sha256"]:
        raise ValueError("Embedding snapshot feed checksum mismatch")
    for shard in manifest["shards"]:
        path = directory / shard["name"]
        if checksum(path) != shard["sha256"]:
            raise ValueError(f"Embedding shard checksum mismatch: {path.name}")
        with gzip.open(path, "rb") as stream:
            for _ in range(shard["count"]):
                kind, identifier, *vector = RECORD.unpack(stream.read(RECORD.size))
                yield KINDS[kind], identifier, vector
            if stream.read(1):
                raise ValueError(f"Unexpected trailing embedding records: {path.name}")
