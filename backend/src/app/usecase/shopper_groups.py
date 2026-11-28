from dataclasses import replace

from app.usecase.search_results import Block, Group, Product


def shopper_groups(groups: list[Group], blocks: list[Block]) -> tuple[list[Group], list[Block]]:
    seen: set[int] = set()
    primary = []
    companions: list[Product] = []
    for group in groups:
        products = []
        for product in group.products:
            if product.role == "complement":
                companions.append(product)
            elif product.family_id not in seen:
                products.append(product)
                seen.add(product.family_id)
        count = sum(p.available and p.role in {"exact", "replacement"} for p in products)
        primary.append(replace(group, products=products, shortfall=max(0, 4 - count)))

    secondary = []
    for block in [Block(kind="complements", reason="", products=companions), *blocks]:
        unique = []
        for product in block.products:
            if product.family_id not in seen:
                unique.append(product)
                seen.add(product.family_id)
        if unique:
            secondary.append(replace(block, products=unique))
    return primary, secondary
