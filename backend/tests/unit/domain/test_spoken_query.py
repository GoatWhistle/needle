import pytest

from app.domain.spoken_query import clean_transcript


@pytest.mark.parametrize(
    ("transcript", "query"),
    [
        ("Касперский.", "касперский"),
        (" Астра Линукс, Воронеж? ", "астра линукс, воронеж"),
        ("  ", ""),
        ("!?.", ""),
        ("Office 365!", "office 365"),
        ("Версия 1.2?", "версия 1.2"),
    ],
)
def test_clean_transcript_keeps_the_query_words_and_numbers(transcript: str, query: str) -> None:
    assert clean_transcript(transcript) == query
