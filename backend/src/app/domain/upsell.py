from collections.abc import Sequence

from app.domain.catalog_identity import catalog_key
from app.domain.search import SearchFamily


def complementary(
    families: Sequence[SearchFamily], target_category: int, excluded: set[int], limit: int
) -> list[int]:
    eligible = (
        f
        for f in families
        if f.category_id == target_category and f.available_count > 0 and f.id not in excluded
    )
    ranked = sorted(eligible, key=lambda f: (-f.popularity, f.name, f.id))
    return [f.id for f in ranked[:limit]]


_DIMENSIONS = {
    "os": {
        "os",
        "ос",
        "операционная система",
        "операционные системы",
        "совместимые ос",
        "поддерживаемые ос",
        "поддерживаемые операционные системы",
        "operating system",
    },
    "platform": {
        "platform",
        "платформа",
        "совместимые платформы",
        "поддерживаемые платформы",
        "совместимая архитектура платформа",
        "архитектура процессора",
    },
    "os_version": {
        "версия ос",
        "поддерживаемые версии ос",
        "версия операционной системы",
        "os version",
    },
    "platform_version": {"версия платформы", "platform version"},
}

_UNKNOWN = {
    "",
    "нет",
    "другое",
    "прочее",
    "другое или отсутствует",
    "не указано",
    "не указан",
    "не указана",
    "не определено",
    "нет данных",
    "отсутствует",
    "не применяется",
    "не применимо",
    "без ос",
    "без операционной системы",
    "unknown",
    "none",
    "n a",
    "not applicable",
    "not specified",
}


def compatibility_attributes(attributes: dict[str, list[str]]) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for label, values in attributes.items():
        key = catalog_key(label)
        dimension = next((d for d, names in _DIMENSIONS.items() if key in names), None)
        if dimension is None:
            continue
        for value in values:
            canonical = " ".join(value.casefold().split())
            if catalog_key(value) not in _UNKNOWN:
                result.setdefault(dimension, {})[canonical] = value
    return result


def coverage(
    source: dict[str, dict[str, str]], target: dict[str, list[str]]
) -> dict[str, list[str]]:
    supported = compatibility_attributes(target)
    if not source or any(
        values.keys() - supported.get(d, {}).keys() for d, values in source.items()
    ):
        return {}
    matched: dict[str, list[str]] = {}
    for dimension, values in source.items():
        if dimension in {"os_version", "platform_version"}:
            label = "ОС" if dimension == "os_version" else "Платформа"
            matched.setdefault("version", []).extend(f"{label} {v}" for v in values.values())
        else:
            matched[dimension] = list(values.values())
    return matched
