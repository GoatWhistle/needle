from app.domain.model_selection import ModelPick, ModelSelection, ground_selection


def test_keeps_model_order_and_traces_each_dropped_pick() -> None:
    selection = ModelSelection(tuple(ModelPick(id_, "Relevant") for id_ in (3, 999, 1, 3, 2)))

    grounded = ground_selection(selection, (1, 2, 3))

    assert grounded.ids == (3, 1, 2)
    assert [(row.id, row.reason) for row in grounded.dropped] == [
        (999, "not_candidate"),
        (3, "duplicate"),
    ]


def test_abstention_has_no_picks() -> None:
    selection = ModelSelection((ModelPick(2, "Relevant"),), abstain=True)

    assert ground_selection(selection, (2,)).ids == ()
