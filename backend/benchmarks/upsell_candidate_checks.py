import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from app.domain.catalog import available
from app.domain.inference import JsonSchema
from app.usecase.dto import Catalog, Family, Position, UpsellRule

BENEFIT_VERBS = (
    "Восстановите",
    "Защитите",
    "Настройте",
    "Сохраните",
    "Сократите",
    "Упростите",
    "Проверьте",
    "Предотвратите",
    "Снизьте",
    "Отслеживайте",
    "Обновляйте",
    "Подписывайте",
    "Подключите",
    "Ускорьте",
    "Ограничьте",
    "Распределите",
    "Автоматизируйте",
    "Обнаруживайте",
    "Перенесите",
    "Избегайте",
)
_SENTENCE = re.compile(r"[А-ЯЁа-яёA-Za-z0-9 ,%–—-]*[А-ЯЁа-яёA-Za-z0-9%]\.")
_CYRILLIC = re.compile(r"[А-ЯЁа-яё]")
_WORD = re.compile(r"[а-яa-z0-9]+")


@dataclass(frozen=True, slots=True)
class CategorySummary:
    id: int
    name: str
    parent_id: int | None
    family_count: int
    priced_available_count: int
    priced_available_family_count: int
    sample_family_names: tuple[str, ...]


def sample_names(families: list[Family], counts: Counter[int]) -> tuple[str, ...]:
    ranked = sorted(families, key=lambda f: (-counts[f.id], f.name.casefold(), f.id))
    samples: dict[str, None] = {}
    for priced in (True, False):
        pool = [family for family in ranked if bool(counts[family.id]) == priced]
        vendors: dict[str, Family] = {}
        for family in pool:
            vendors.setdefault(family.vendor, family)
        for family in (*vendors.values(), *pool):
            samples[family.name] = None
            if len(samples) == 5:
                return tuple(samples)
    return tuple(samples)


def summarize(catalog: Catalog, positions: Iterable[Position]) -> dict[int, CategorySummary]:
    counts = Counter(p.family_id for p in positions if available(p))
    families: defaultdict[int, list[Family]] = defaultdict(list)
    for family in catalog.families:
        families[family.category_id].append(family)
    summaries: dict[int, CategorySummary] = {}
    for category in catalog.categories:
        members = families[category.id]
        summaries[category.id] = CategorySummary(
            category.id,
            category.name,
            category.parent_id,
            len(members),
            sum(counts[f.id] for f in members),
            sum(counts[f.id] > 0 for f in members),
            sample_names(members, counts),
        )
    return summaries


def words(text: str) -> frozenset[str]:
    return frozenset(_WORD.findall(text.casefold().replace("ё", "е")))


def reason_problems(reason: str) -> list[str]:
    problems: list[str] = []
    if len(reason) > 120:
        problems.append("reason_over_120_characters")
    if not _SENTENCE.fullmatch(reason) or "  " in reason or not _CYRILLIC.search(reason):
        problems.append("reason_not_one_plain_russian_sentence")
    lead, _, benefit = reason.partition(" ")
    if lead not in BENEFIT_VERBS or len(words(benefit)) < 2:
        problems.append("reason_missing_concrete_buyer_benefit")
    return problems


def category_fields(category: CategorySummary | None, category_id: object) -> JsonSchema:
    return {
        "id": category_id,
        "name": category.name if category else None,
        "family_count": category.family_count if category else None,
        "priced_available_count": category.priced_available_count if category else None,
        "priced_available_family_count": category.priced_available_family_count
        if category
        else None,
    }


def filter_proposals(
    proposals: Sequence[object],
    categories: Mapping[int, CategorySummary],
    rules: Sequence[UpsellRule],
) -> tuple[list[JsonSchema], list[JsonSchema]]:
    existing = {(r.category_id, r.needed_category_id): r.reason for r in rules}
    eligible: dict[tuple[int, int], tuple[str, str]] = {}
    accepted: list[JsonSchema] = []
    rejected: list[JsonSchema] = []
    for index, proposal in enumerate(proposals, start=1):
        row: JsonSchema = {"index": index, "proposal": proposal}
        if not isinstance(proposal, dict):
            rejected.append({**row, "rejection_reasons": ["invalid_proposal"]})
            continue
        source_id, target_id = proposal.get("category_id"), proposal.get("needed_category_id")
        reason, scenario = proposal.get("reason"), proposal.get("scenario")
        source = categories.get(source_id) if type(source_id) is int else None
        target = categories.get(target_id) if type(target_id) is int else None
        row["source_category"] = category_fields(source, source_id)
        row["needed_category"] = category_fields(target, target_id)

        problems: list[str] = []
        for label, category in (("source", source), ("needed", target)):
            if category is None:
                problems.append(f"unknown_{label}_category")
            elif not category.priced_available_count:
                problems.append(f"no_priced_available_{label}_positions")
        if isinstance(reason, str):
            problems.extend(reason_problems(reason))
        else:
            problems.append("missing_reason")
        if not isinstance(scenario, str) or not scenario.strip():
            problems.append("missing_scenario")

        if source and target:
            pair = (source.id, target.id)
            reverse = (target.id, source.id)
            if source.id == target.id:
                problems.append("self_pair")
            if pair in existing:
                problems.append("duplicate_existing_rule")
            if pair in eligible:
                problems.append("duplicate_candidate")
            if isinstance(reason, str) and isinstance(scenario, str):
                if reverse in existing and words(reason) == words(existing[reverse]):
                    problems.append("reverse_without_own_justification")
                if reverse in eligible:
                    reverse_reason, reverse_scenario = eligible[reverse]
                    if words(reason) == words(reverse_reason) or words(scenario) == words(
                        reverse_scenario
                    ):
                        problems.append("reverse_without_own_justification")
                if not problems:
                    eligible[pair] = (reason, scenario)
        if problems:
            rejected.append({**row, "rejection_reasons": problems})
        else:
            accepted.append(row)
    return accepted, rejected
