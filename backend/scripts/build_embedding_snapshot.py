import argparse
import asyncio
import gzip
import json
import math
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

from app.adapter.embeddings.bge_m3 import MAX_TOKENS, BgeM3
from app.adapter.embeddings.snapshot import KINDS, MODEL, RECORD, REVISION, checksum


def documents(feed: Path) -> list[tuple[int, int, str]]:
    categories: dict[int, str] = {}
    families: dict[int, tuple[int, str]] = {}
    with gzip.open(feed) as source:
        for _, node in ET.iterparse(source):
            if node.tag == "category":
                identifier = int(node.attrib["id"])
                parent = int(node.get("parentId", "0"))
                name = (node.text or "").strip()
                categories[identifier] = " / ".join(filter(None, [categories.get(parent), name]))
            elif node.tag == "offer":
                position = int(node.attrib["id"])
                group = int(node.get("group_id", str(-position)))
                if group not in families or position < families[group][0]:
                    category = int(node.findtext("categoryId") or "0")
                    name = node.findtext("name") or ""
                    vendor = (node.findtext("vendor") or "").strip()
                    text = categories.get(group) or f"{categories.get(category, '')} — {name}"
                    if vendor and vendor.casefold() not in text.casefold():
                        text = f"{vendor} — {text}"
                    families[group] = position, text
                node.clear()
    return [
        *((0, group, text) for group, (_, text) in sorted(families.items())),
        *((1, category, text) for category, text in sorted(categories.items())),
    ]


async def build(feed: Path, directory: Path, device: str) -> None:
    rows = documents(feed)
    model = BgeM3(device)
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as temporary:
        staging = Path(temporary)
        shards: list[dict[str, str | int]] = []
        for offset in range(0, len(rows), 8192):
            chunk = rows[offset : offset + 8192]
            path = staging / "vectors.bin.gz"
            with (
                path.open("wb") as raw,
                gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as out,
            ):
                for start in range(0, len(chunk), 128):
                    batch = chunk[start : start + 128]
                    vectors = await model.embed_documents([text for _, _, text in batch])
                    for (kind, identifier, _), vector in zip(batch, vectors, strict=True):
                        if not 0.99 <= math.hypot(*vector) <= 1.01:
                            raise ValueError(f"Invalid vector norm for {KINDS[kind]} {identifier}")
                        out.write(RECORD.pack(kind, identifier, *vector))
                    print(f"{offset + start + len(batch)}/{len(rows)}", flush=True)
            digest = checksum(path)
            name = f"vectors-{offset:06}-{digest[:12]}.bin.gz"
            path.replace(directory / name)
            shards.append({"name": name, "count": len(chunk), "sha256": digest})
        manifest = {
            "model": MODEL,
            "revision": REVISION,
            "max_tokens": MAX_TOKENS,
            "feed_sha256": checksum(feed),
            "format": "le-u8-kind-i64-id-1024-f16-v1",
            "kinds": KINDS,
            "shards": shards,
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (staging / "manifest.json").replace(directory / "manifest.json")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feed", type=Path, default=Path("data/feed/catalog.xml.gz"))
    parser.add_argument("--output", type=Path, default=Path("data/embeddings"))
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args(argv)
    asyncio.run(build(args.feed, args.output, args.device))


if __name__ == "__main__":
    main()
