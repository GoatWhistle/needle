import gzip
import hashlib
import json
import os
import tempfile
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from app.usecase.interface.enrichment import Enrichment

FILENAME = "catalog-v1.json.gz"


def write_snapshot(path: Path, rows: Sequence[Enrichment], catalog_digest: str) -> None:
    payload = {
        "version": 1,
        "catalog_sha256": catalog_digest,
        "families": [asdict(r) for r in sorted(rows, key=lambda r: r.family_id)],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = temp.name
        try:
            with gzip.GzipFile(
                filename="", fileobj=temp, mode="wb", compresslevel=9, mtime=0
            ) as stream:
                stream.write(content)
            temp.flush()
            os.fchmod(temp.fileno(), 0o644)
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def read_snapshot(path: Path, catalog_digest: str) -> tuple[str, list[Enrichment]]:
    content = path.read_bytes()
    payload = json.loads(gzip.decompress(content))
    if payload["version"] != 1 or payload["catalog_sha256"] != catalog_digest:
        raise ValueError("Enrichment snapshot differs from the catalog feed or expected version")
    rows = [
        Enrichment(
            r["family_id"],
            r["source_position"],
            r["enriched_by"],
            r["purpose"],
            tuple(r["attributes"]),
            tuple(r["synonyms"]),
            {int(k): v for k, v in r["offers"].items()},
        )
        for r in payload["families"]
    ]
    return hashlib.sha256(content).hexdigest(), rows
