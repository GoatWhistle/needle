from app.domain.retrieval import reciprocal_rank
from app.domain.search import Hit


def test_fusion_keeps_evidence_from_both_indexes_and_separates_entity_types() -> None:
    text = [Hit(kind="category", id=2, score=2.0), Hit(kind="family", id=2, score=1.5)]
    vector = [Hit(kind="family", id=2, score=0.8)]
    hits = reciprocal_rank(text, vector)
    assert [(h.kind, h.id) for h in hits] == [("family", 2), ("category", 2)]
    assert hits[0].semantic == 0.8 and hits[0].lexical == 1.5
    assert hits[1].semantic is None
