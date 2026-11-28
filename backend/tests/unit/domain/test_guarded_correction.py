from tests.unit.domain.test_search_rules import catalog, family

from app.domain.intent import infer


def test_spelling_neighbor_cannot_replace_a_dictionary_word() -> None:
    result = infer("почта фирмы", catalog(family(1, "Почва фирмы")))
    assert result.normalized == "почта фирма"
    assert result.corrected_query is None
    assert any(
        edit.original == "почта" and edit.proposed == "почва" and not edit.accepted
        for edit in result.correction_decisions
    )


def test_layout_fragments_do_not_ground_a_known_russian_word() -> None:
    data = catalog(family(1, "e tools"), family(2, "ufknthbz server"))
    result = infer("бухгалтерия", data)
    assert result.normalized == "бухгалтерия"
    assert result.corrected_query is None


def test_multiword_exact_family_allows_transliteration_of_protected_term() -> None:
    data = catalog(family(3, "Nova Optimum"))
    assert infer("нова оптимум", data).family_id == 3
    assert infer("оптимум", data).normalized == "оптимум"


def test_punctuation_does_not_remove_dictionary_protection() -> None:
    result = infer("почта, фирмы!", catalog(family(1, "Почва фирмы")))
    assert result.corrected_query is None
    assert result.normalized == "почта фирма"


def test_mixed_script_name_keeps_an_alias_and_repairs_a_transposition() -> None:
    result = infer("астра linxu", catalog(family(1, "Astra Linux")))
    assert result.normalized == "astra linux"
    assert result.family_id == 1
    assert any(edit.accepted and edit.kind == "spelling" for edit in result.correction_decisions)


def test_ambiguous_transliterated_name_does_not_override_dictionary() -> None:
    data = catalog(family(1, "Nova Optimum"), family(2, "Nova Optimum", vendor="other"))
    result = infer("нова оптимум", data)
    assert result.corrected_query is None
    assert result.family_id is None
