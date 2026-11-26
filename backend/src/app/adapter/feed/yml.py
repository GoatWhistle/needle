import gzip
import hashlib
from collections import defaultdict
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from app.domain.catalog_identity import HardwarePosition, group_hardware
from app.usecase.dto import Catalog, Category, Family, Position, Vendor


def required(element: ET.Element, tag: str) -> str:
    value = element.findtext(tag)
    if not value:
        raise ValueError(f"Missing {tag} on offer {element.get('id')}")
    return value


def elements(path: Path, tags: set[str]) -> Iterator[ET.Element]:
    with gzip.open(path, "rb") as stream:
        stack: list[ET.Element] = []
        for event, node in ET.iterparse(stream, events=("start", "end")):
            if event == "start":
                stack.append(node)
                continue
            if node.tag in tags:
                yield node
            if node.tag in ("offer", "category"):
                stack[-2].remove(node)
                node.clear()
            stack.pop()


class CatalogFeed:
    def __init__(self, path: Path) -> None:
        self.path = path

    def digest(self) -> str:
        with self.path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    def catalog(self) -> Catalog:
        nodes: dict[int, Category] = {}
        vendors: dict[str, Vendor] = {}
        families: dict[int, Family] = {}
        hardware: list[HardwarePosition] = []
        for element in elements(self.path, {"offer", "category"}):
            id_ = int(element.attrib["id"])
            if element.tag == "category":
                parent = element.get("parentId")
                nodes[id_] = Category(
                    id=id_, name=element.text or "", parent_id=int(parent) if parent else None
                )
                continue
            slug = urlsplit(required(element, "vendorUrl")).path.strip("/")
            vendors[slug] = Vendor(name=required(element, "vendor"), slug=slug)
            category_id = int(required(element, "categoryId"))
            group = element.get("group_id")
            if group is None:
                hardware.append(HardwarePosition(id_, slug, category_id, required(element, "name")))
            elif int(group) not in families:
                families[int(group)] = Family(
                    id=int(group),
                    name=nodes[int(group)].name,
                    vendor=slug,
                    category_id=category_id,
                    product_type="software",
                )
        mapping = group_hardware(hardware)
        for item in hardware:
            if mapping[item.id] == -item.id:
                families[-item.id] = Family(
                    id=-item.id,
                    name=item.name,
                    vendor=item.vendor,
                    category_id=item.category,
                    product_type="hardware",
                )
        included: set[int] = set()
        for family in families.values():
            ancestor: int | None = family.category_id
            while ancestor is not None and ancestor not in included:
                included.add(ancestor)
                ancestor = nodes[ancestor].parent_id
        return Catalog(
            vendors=tuple(vendors.values()),
            categories=tuple(nodes[i] for i in sorted(included)),
            families=tuple(families.values()),
            hardware_families=mapping,
        )

    def positions(self, catalog: Catalog) -> Iterator[Position]:
        for element in elements(self.path, {"offer"}):
            id_ = int(element.attrib["id"])
            group = element.get("group_id")
            attrs: dict[str, list[str]] = defaultdict(list)
            for param in element.findall("param"):
                if param.text:
                    attrs[param.attrib["name"]].append(param.text)
            yield Position(
                id=id_,
                family_id=int(group) if group else catalog.hardware_families[id_],
                name=required(element, "name"),
                url=required(element, "url"),
                description=element.findtext("description") or "",
                price=int(Decimal(required(element, "price")) * 100),
                old_price=int(Decimal(element.findtext("oldprice") or "0") * 100),
                available=element.get("available") == "true",
                picture_url=element.findtext("picture"),
                attributes=dict(attrs),
            )
