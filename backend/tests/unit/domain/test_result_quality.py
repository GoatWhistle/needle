from dataclasses import replace

from app.domain.category_scope import Capability, CategoryScope, ScopeMatch
from app.domain.result_quality import OfferFit, assess_quality
from app.domain.search import CorrectionDecision, Intent, SearchCatalog, SearchFamily


def test_full_group_outside_reviewed_scope_is_repairable() -> None:
    family = SearchFamily(
        id=1,
        name="First",
        vendor="v",
        vendor_name="V",
        category_id=2,
        category="Test",
        product_type="hardware",
        description="",
        variant_count=1,
        available_count=1,
        popularity=1,
        margin=1,
    )
    catalog = SearchCatalog(
        {i: replace(family, id=i) for i in range(1, 6)},
        {},
        scopes=(
            CategoryScope("reviewed", (), (), False, (Capability(5, "main", "feed", "fact"),)),
        ),
    )
    intent = Intent(
        normalized="request", scopes=(ScopeMatch("reviewed", None, None, None, "term"),)
    )
    offers = tuple(OfferFit(i, i, True, True, False, True) for i in range(1, 5))
    quality = assess_quality(intent, catalog, offers, ("reviewed",), frozenset())
    assert quality.visible == 4 and quality.scope_conflict and quality.eligible
    assert quality.score == (False, 0)
    good = assess_quality(
        intent, catalog, (replace(offers[0], family_id=5),), ("reviewed",), frozenset()
    )
    assert good.score == (True, 1) and not good.eligible


def test_ungrounded_change_to_known_word_requires_independent_lead() -> None:
    intent = Intent(
        normalized="work",
        correction_decisions=(
            CorrectionDecision(
                original="работа",
                proposed="work",
                kind="layout",
                accepted=True,
                reason="catalog_evidence",
            ),
        ),
    )
    catalog = SearchCatalog({}, {})
    offers = (OfferFit(1, 10, True, True, False, True),)
    quality = assess_quality(intent, catalog, offers, ("documents",), frozenset())
    assert quality.eligible and quality.blocked_edit_unresolved
