import re

from v4_scoring import is_priced

from app.domain.inference import JsonSchema
from app.domain.license_constraints import purchase_fact

UNAVAILABLE_ROLES = {"requested", "unpriced"}
REMOTE = re.compile(
    r"удал[её]нн\w* (?:доступ|управление)|remote (?:access|desktop|control)", re.IGNORECASE
)
SERVICE = re.compile(r"^\s*(?:услуг[аи]|service)\b", re.IGNORECASE)
SUPPORT = re.compile(r"техподдержк|техническ\w* поддержк|\btechnical support\b", re.IGNORECASE)


def forbidden(card: JsonSchema, label: JsonSchema, mode: str | None) -> list[str]:
    kinds = []
    title = card["position_name"]
    if card["family_id"] in label["forbidden_family_ids"]:
        kinds.append("forbidden_family")
    if card["product_type"] == "hardware":
        kinds.append("hardware")
    if mode == "support" or SUPPORT.search(title):
        kinds.append("support")
    if SERVICE.search(title) or card["product_type"] == "service":
        kinds.append("service")
    if REMOTE.search(card["name"]) or REMOTE.search(title) or REMOTE.search(card["category"]):
        kinds.append("remote_access")
    return kinds


def owner_score(label: JsonSchema, response: JsonSchema) -> JsonSchema:
    cards = [p for group in response["groups"] for p in group["products"]][:4]
    visible = []
    violations: dict[str, list[JsonSchema]] = {"forbidden": [], "unlabelled": [], "secondary": []}
    for rank, card in enumerate(cards, 1):
        mode, evidence, source = purchase_fact(card["position_name"], card["attributes"])
        identifier = {"family_id": card["family_id"], "position_id": card["position_id"]}
        forbidden_kinds = forbidden(card, label, mode)
        if forbidden_kinds:
            violations["forbidden"].append({**identifier, "kinds": forbidden_kinds})
        if not is_priced(card) and card.get("role") not in UNAVAILABLE_ROLES:
            violations["unlabelled"].append(identifier)
        if rank == 1 and card["family_id"] in label["acceptable_unavailable_secondary_only"]:
            violations["secondary"].append(identifier)
        visible.append(
            {
                **identifier,
                "rank": rank,
                "name": card["name"],
                "position_name": card["position_name"],
                "product_type": card["product_type"],
                "category": card["category"],
                "available": card["available"],
                "priced": is_priced(card),
                "role": card.get("role"),
                "license": {"mode": mode, "evidence": evidence, "source": source},
                "forbidden_kinds": forbidden_kinds,
            }
        )
    first = visible[0] if visible else {}
    checks = {
        "first_family": first.get("family_id") in label["acceptable_first_available"],
        "first_available": bool(first.get("priced")),
        "first_product_license": bool(
            first
            and first["product_type"] == "software"
            and first["license"]["mode"] == "new"
            and not first["forbidden_kinds"]
        ),
        "unavailable_labelled": not violations["unlabelled"],
        "unavailable_secondary": not violations["secondary"],
        "no_forbidden_items": not violations["forbidden"],
    }
    return {
        "pass": all(checks.values()),
        "checks": checks,
        "violations": violations,
        "first_four": visible,
    }


def compare_owner(a: JsonSchema, b: JsonSchema) -> JsonSchema:
    lost = [key for key in a["checks"] if a["checks"][key] and not b["checks"][key]]
    added = {
        key: [row for row in values if row not in a["violations"][key]]
        for key, values in b["violations"].items()
    }
    return {
        "A": a,
        "B": b,
        "lost_conditions": lost,
        "new_violations": added,
        "worse": bool(lost or any(added.values())),
    }
