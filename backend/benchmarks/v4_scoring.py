import gzip
import json
import re
from collections import Counter
from collections.abc import Iterable
from datetime import date
from pathlib import Path
from typing import cast

from app.domain.inference import JsonSchema

PRODUCT_ROLES = frozenset({"exact", "replacement"})
AUXILIARY_ROLES = frozenset({"requested", "unpriced"})


def normalized_query(value: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+", value.casefold().replace("ё", "е")))


def require_date(document: JsonSchema) -> None:
    try:
        value = document["date"]
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError(value)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("A valid ISO date is required") from exc


def validate_labels(document: JsonSchema, previous: Iterable[str] = ()) -> list[JsonSchema]:
    require_date(document)
    queries = document.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("No labelled queries")
    seen_text = {normalized_query(query) for query in previous}
    seen_ids: set[str] = set()
    for row in queries:
        identifier = row["id"]
        tokens = normalized_query(row["query"])
        if not tokens or tokens in seen_text or identifier in seen_ids:
            raise ValueError(f"Empty or duplicate label: {identifier}")
        seen_text.add(tokens)
        seen_ids.add(identifier)
        for key in ("acceptable_first", "acceptable_top_four", "alternatives"):
            ids = row[key]
            if not isinstance(ids, list) or any(type(value) is not int for value in ids):
                raise ValueError(f"Invalid family IDs: {identifier}/{key}")
        if row["absence"] not in {"none", "unavailable", "absent"} or (
            row["absence"] != "none" and not row["absence_evidence"]
        ):
            raise ValueError(f"Missing or invalid absence evidence: {identifier}")
        if not all(row[key] for key in ("stratum", "expected_first", "review_evidence")):
            raise ValueError(f"Incomplete review label: {identifier}")
        if type(row["credible_four"]) is not bool or (
            row["credible_four"] and len(set(row["acceptable_top_four"])) < 4
        ):
            raise ValueError(f"Invalid credible-four label: {identifier}")
    return cast(list[JsonSchema], queries)


def validate_run(document: JsonSchema, expected: Iterable[str] = ()) -> None:
    require_date(document)
    cases = document.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("No run cases")
    seen: set[str] = set()
    for row in cases:
        identifier = row["id"]
        if (
            identifier in seen
            or not row.get("passes")
            or any(not isinstance(sample.get("response"), dict) for sample in row["passes"])
        ):
            raise ValueError(f"Duplicate case or missing run output: {identifier}")
        seen.add(identifier)
    if missing := set(expected) - seen:
        raise ValueError(f"Missing run outputs: {', '.join(sorted(missing))}")


def read_run(path: Path, expected: Iterable[str] = ()) -> JsonSchema:
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    payload = cast(JsonSchema, json.loads(data))
    validate_run(payload, expected)
    return payload


def write_run(path: Path, document: JsonSchema) -> None:
    validate_run(document)
    data = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode()
    if path.suffix == ".gz":
        data = gzip.compress(data, mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(data)


def is_priced(product: JsonSchema) -> bool:
    return bool(product["available"] and product["price_kopecks"] > 0)


def is_verified(product: JsonSchema) -> bool:
    return (
        product.get("role") in PRODUCT_ROLES
        and is_priced(product)
        and all(check["state"] == "verified" for check in product.get("constraint_checks", ()))
    )


def is_labelled_unknown(product: JsonSchema) -> bool:
    return product.get("role") in {"unknown", "unverified"} and any(
        check["state"] == "unknown" and check.get("field")
        for check in product.get("constraint_checks", ())
    )


def shows_absence(result: JsonSchema, expected: str) -> bool:
    absence = result.get("absence")
    return bool(absence and absence["kind"] == expected and absence.get("reason"))


def first_family_matches(label: JsonSchema, result: JsonSchema, first: JsonSchema) -> bool:
    if not first:
        return label["absence"] != "none" and shows_absence(result, label["absence"])
    families = label["alternatives"] if label["absence"] == "absent" else label["acceptable_first"]
    return bool(first["family_id"] in families)


def first_is_correct(label: JsonSchema, result: JsonSchema, first: JsonSchema) -> bool:
    if not first:
        return label["absence"] != "none" and shows_absence(result, label["absence"])
    role = first.get("role")
    if role in label["forbidden_roles"] or any(
        check["state"] == "mismatch" for check in first.get("constraint_checks", ())
    ):
        return False
    if label["required_roles"] and role not in label["required_roles"]:
        return False
    identifier = first["family_id"]
    if label["absence"] == "absent":
        return role == "replacement" and identifier in label["alternatives"]
    if label["absence"] == "unavailable" and identifier in label["acceptable_first"]:
        return role in AUXILIARY_ROLES or shows_absence(result, "unavailable")
    return bool(identifier in label["acceptable_first"])


def score_search(label: JsonSchema, result: JsonSchema) -> JsonSchema:
    shown = [product for group in result["groups"] for product in group["products"]]
    slots = [p for p in shown if p.get("role") not in AUXILIARY_ROLES][:4]
    first = shown[0] if shown else {}
    ids = {p["family_id"] for p in slots}
    accepted = ids.intersection(label["acceptable_top_four"])
    duplicates = Counter(p["family_id"] for p in shown)
    priced_matches = [p for p in slots if p.get("role") in PRODUCT_ROLES and is_priced(p)]
    strict_first = first_is_correct(label, result, first)
    return {
        "first_family_id": first.get("family_id"),
        "first_family_relevant": first_family_matches(label, result, first),
        "first_role_and_license_correct": strict_first,
        "first_correct": strict_first,
        "generic_empty": not shown
        and not any(shows_absence(result, kind) for kind in ("absent", "unavailable")),
        "visible": len(ids),
        "verified": len({p["family_id"] for p in slots if is_verified(p)}),
        "priced_matches": len({p["family_id"] for p in priced_matches}),
        "available": len({p["family_id"] for p in slots if is_priced(p)}),
        "unknown": len(
            {p["family_id"] for p in slots if p.get("role") in {"unknown", "unverified"}}
        ),
        "unknown_labelled": len({p["family_id"] for p in slots if is_labelled_unknown(p)}),
        "compatible_companions": len(
            {
                p["family_id"]
                for p in slots
                if p.get("role") == "complement" and p.get("compatibility")
            }
        ),
        "acceptable_slots": len(accepted),
        "credible_four_visible": len(accepted) == 4 if label["credible_four"] else None,
        "duplicates": sorted(identifier for identifier, count in duplicates.items() if count > 1),
    }
