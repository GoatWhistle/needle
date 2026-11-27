from unicodedata import category


def clean_transcript(transcript: str) -> str:
    query = transcript.strip().lower()
    end = len(query)
    while end and (query[end - 1].isspace() or category(query[end - 1]).startswith("P")):
        end -= 1
    return query[:end]


MAX_AUDIO_BYTES = 1_048_576
MAX_AUDIO_SECONDS = 15
AUDIO_TYPES = frozenset({"audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg"})
