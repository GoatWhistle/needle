import gzip
import json
from pathlib import Path

import pytest

from app.adapter.embeddings.snapshot import MODEL, RECORD, REVISION, checksum, iter_snapshot


def test_snapshot_ids_and_integrity(tmp_path: Path) -> None:
    feed = tmp_path / "feed"
    feed.write_bytes(b"feed")
    shard = tmp_path / "vectors.gz"
    vector = [0.5] * 1024
    shard.write_bytes(
        gzip.compress(
            RECORD.pack(0, 109, *vector)
            + RECORD.pack(0, -109, *vector)
            + RECORD.pack(1, 109, *vector)
        )
    )
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "model": MODEL,
                "revision": REVISION,
                "format": "le-u8-kind-i64-id-1024-f16-v1",
                "feed_sha256": checksum(feed),
                "shards": [{"name": shard.name, "count": 3, "sha256": checksum(shard)}],
            }
        )
    )
    assert list(iter_snapshot(tmp_path, feed)) == [
        ("family", 109, vector),
        ("family", -109, vector),
        ("category", 109, vector),
    ]
    feed.write_bytes(b"changed feed")
    with pytest.raises(ValueError, match="feed checksum"):
        list(iter_snapshot(tmp_path, feed))
    feed.write_bytes(b"feed")
    shard.write_bytes(b"truncated")
    with pytest.raises(ValueError, match="shard checksum"):
        list(iter_snapshot(tmp_path, feed))
