from app.domain.evaluation import (
    Card,
    Latency,
    Ratio,
    Reference,
    clarification_matches,
    four_available,
    latency,
    precision_at_4,
    ratio,
    reference_first,
)


def test_category_reference_checks_vendor_scope_at_first_rank() -> None:
    reference = Reference("category", frozenset({17}), 1033, "cyberprotect")
    cards = (Card(17, True, 1033, "cyberprotect"),)
    assert reference_first(reference, cards) is True
    assert (
        reference_first(reference, (), first_category=1033, category_vendor="cyberprotect") is True
    )
    assert reference_first(reference, cards, first_category=1033, category_vendor="other") is False
    assert reference_first(reference, (Card(17, True),)) is True
    assert reference_first(reference, (Card(17, True, 1033, "other"),)) is False
    assert reference_first(reference, (Card(None, None), *cards)) is None


def test_vendor_reference_accepts_frozen_family_set() -> None:
    reference = Reference("vendor", frozenset({17, 18}), None, "webinar")
    assert reference_first(reference, (Card(18, False),)) is True
    assert reference_first(reference, (Card(19, True, 20, "webinar"),)) is False


def test_precision_counts_distinct_ranks_and_excludes_unmapped_cases() -> None:
    cards = (Card(1, True), Card(1, True), Card(2, True), Card(3, True), Card(4, True))
    assert precision_at_4(cards, frozenset({1, 3, 4})) == 2
    assert precision_at_4(cards[:1], frozenset({1})) == 1
    assert precision_at_4((), frozenset({1})) == 0
    assert precision_at_4((Card(None, None),), frozenset({1})) is None
    assert ratio([1, None, 0], 3, slots=4) == Ratio(1, 8, 3, 0.125)


def test_availability_counts_distinct_families_across_the_full_result() -> None:
    cards = (Card(1, True), Card(1, True), Card(2, False), Card(3, True), Card(4, True))
    assert four_available(cards) is False
    assert four_available((*cards, Card(None, None))) is None
    assert four_available((*cards, Card(None, None), Card(5, True))) is True


def test_clarification_compares_the_offered_category_set() -> None:
    assert clarification_matches(frozenset({650, 1033}), [1033, 650])
    assert not clarification_matches(frozenset({650, 1033}), [1033])
    assert not clarification_matches(frozenset({650, 1033}), [1033, 650, None])


def test_latency_uses_nearest_rank_p95() -> None:
    assert latency(range(1, 21)) == Latency(10.5, 19, 20)
    assert latency([None]) == Latency(None, None, 0)
