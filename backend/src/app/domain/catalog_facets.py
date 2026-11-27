from collections import defaultdict

from app.domain.normalization import normalize
from app.domain.search import Hit, RankedFamily, SearchCatalog, SearchFamily


def _meaning(token: str, family: SearchFamily) -> str | None:
    category = normalize(family.category)
    if token == "сервер":
        if family.product_type == "hardware" and "сервер" in category.split():
            return "hardware"
        if family.product_type == "software" and (
            "серверное по" in family.category.casefold() or "операционный система" in category
        ):
            return "software"
    if token in {"облако", "cloud"}:
        if "виртуализация" in category:
            return "virtualization"
        if "резервный копирование" in category:
            return "backup"
        if "антивирус" in category:
            return "security"
    return None


def catalog_facets(
    token: str, hits: list[Hit], catalog: SearchCatalog, excluded: frozenset[int]
) -> dict[tuple[str, int | None], list[RankedFamily]]:
    if token not in {"сервер", "облако", "cloud"}:
        return {}
    words = {"сервер", "серверный"} if token == "сервер" else {"облако", "облачный", "cloud"}
    scores = {h.id: h.score for h in hits if h.kind == "family"}
    scopes: dict[str, dict[int, list[RankedFamily]]] = defaultdict(lambda: defaultdict(list))
    for family in catalog.families.values():
        meaning = _meaning(token, family)
        if not meaning or family.id in excluded or family.category_id not in catalog.categories:
            continue
        title = set(normalize(family.name).split())
        if title & {
            "лицензия",
            "cal",
            "дополнение",
            "модуль",
            "поддержка",
            "плагин",
            "plugin",
            "addon",
        }:
            continue
        in_title = bool(words & title)
        if not in_title and not words.intersection(normalize(family.description).split()):
            continue
        score = in_title + scores.get(family.id, 0.0)
        scopes[meaning][family.category_id].append(
            RankedFamily(id=family.id, verdict="exact", score=score)
        )
    if len(scopes) < 2:
        return {}
    result: dict[tuple[str, int | None], list[RankedFamily]] = {}
    for meaning in ("hardware", "software", "virtualization", "backup", "security"):
        if meaning not in scopes:
            continue
        categories = scopes[meaning]

        cid, members = max(categories.items(), key=lambda item: _strength(item, catalog))
        label = meaning if token == "сервер" else "category"
        result[label, cid] = sorted(members, key=lambda r: (-r.score, r.id))
    return result


def _strength(
    item: tuple[int, list[RankedFamily]], catalog: SearchCatalog
) -> tuple[int, int, float, int]:
    cid, members = item
    available = [r for r in members if catalog.families[r.id].available_count]
    return (
        sum(r.score >= 1 for r in available),
        len(available),
        sum(r.score for r in available),
        -cid,
    )
