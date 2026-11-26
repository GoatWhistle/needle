from collections.abc import Sequence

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
