from dataclasses import asdict

from app.domain.inference import JsonSchema
from app.usecase.search_results import Group


def fill_trace(groups: list[Group], *, baseline: bool) -> JsonSchema:
    rows = []
    has_priced_match = False
    first_four: dict[int, bool] = {}
    for group in groups:
        cards = []
        slots = [product for product in group.products if product.role != "requested"]
        for product in slots[:4]:
            role = product.role
            if baseline:
                role = "exact" if product.available else "unpriced"
            matched = product.available and role in ("exact", "replacement")
            has_priced_match |= matched
            if len(first_four) < 4:
                first_four.setdefault(product.family_id, matched)
            cards.append(
                {
                    "family_id": product.family_id,
                    "position_id": product.position_id,
                    "role": role,
                    "compatibility": asdict(product.compatibility)
                    if product.compatibility
                    else None,
                }
            )
        rows.append({"label": group.label, "category_id": group.category_id, "products": cards})
    return {
        "top_four": rows,
        "priced_matches": sum(first_four.values()),
        "has_priced_match": has_priced_match,
    }
