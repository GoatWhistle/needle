import unittest

from scoring import (
    SearchResult,
    compare_search,
    first_family,
    latency,
    missed_brands,
    score,
)


class ScoringTests(unittest.TestCase):
    def test_cleanup_preserves_internal_punctuation_and_numbers(self) -> None:
        self.assertEqual(
            score(" Офис 365, для дома? ", "офис 365 для дома"),
            {
                "word_errors": 0,
                "reference_words": 4,
                "character_errors": 0,
                "reference_characters": 17,
                "exact": False,
            },
        )

    def test_missing_transcript_counts_the_whole_reference_as_deleted(self) -> None:
        self.assertEqual(
            score("слово тест", ""),
            {
                "word_errors": 2,
                "reference_words": 2,
                "character_errors": 10,
                "reference_characters": 10,
                "exact": False,
            },
        )

    def test_numbers_written_with_digits_can_differ_from_the_spoken_reference(
        self,
    ) -> None:
        self.assertEqual(
            score("антивирус на десять", "антивирус на 10")["word_errors"], 1
        )
        self.assertEqual(
            score("антивирус на десять", "антивирус на 10")["character_errors"], 6
        )

    def test_nearest_rank_p95_and_even_sample_median(self) -> None:
        self.assertEqual(latency(list(range(1, 21))), {"n": 20, "p50": 10.5, "p95": 19})
        self.assertEqual(latency([]), {"n": 0, "p50": None, "p95": None})

    def test_empty_pairs_and_errors_are_separate_from_family_matches(self) -> None:
        good = SearchResult(200, 10)
        empty = SearchResult(200)
        failed = SearchResult(503, code="unavailable")
        cases = [
            (good, good, "same_family"),
            (good, SearchResult(200, 8), "different_family"),
            (empty, empty, "both_empty"),
            (empty, good, "typed_empty"),
            (good, empty, "voice_empty"),
            (good, None, "voice_skipped"),
            (failed, good, "typed_error"),
            (good, failed, "voice_error"),
            (failed, failed, "both_error"),
        ]
        for typed, voice, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(compare_search(typed, voice), expected)

    def test_first_family_follows_the_visible_groups(self) -> None:
        groups = {"groups": [{"products": []}, {"products": [{"family_id": -32}]}]}
        self.assertEqual(first_family(groups), -32)
        self.assertIsNone(first_family({"groups": []}))
        with self.assertRaises(TypeError):
            first_family({"groups": [{"products": [{}]}]})

    def test_brand_errors_ignore_accepted_spellings_but_require_the_brand_tokens(
        self,
    ) -> None:
        brands = {"q01": {"Astra Linux": ["астра линукс", "astra linux"]}}
        self.assertEqual(missed_brands("q01", "Astra Linux.", brands), [])
        self.assertEqual(missed_brands("q01", "Астро линукс", brands), ["Astra Linux"])
        self.assertEqual(missed_brands("q10", "Астро линукс", brands), [])
