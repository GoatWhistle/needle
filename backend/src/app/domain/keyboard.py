import re
from collections import Counter

from app.domain.lexicon import Lexicon, correct
from app.domain.normalization import layout, normalize


def _known(text: str, lexicon: Lexicon) -> bool:
    return text in lexicon.terms or all(
        word in lexicon.words or word in lexicon.terms or word.isdigit() for word in text.split()
    )


def _support(phrase: str, lexicon: Lexicon) -> tuple[int, int, int]:
    words = phrase.split()
    if not words:
        return (0, 0, 0)
    if phrase in lexicon.terms:
        return (1, 0, 0)
    unknown = sum(not _known(word, lexicon) for word in words)
    shared = Counter(fid for word in set(words) for fid in lexicon.words.get(word, ()))
    return (0, -unknown, max(shared.values(), default=0))


def interpret_words(text: str, lexicon: Lexicon) -> tuple[str, ...]:
    words = re.split(r"[\s-]+", text.strip().casefold())
    literal_first = []
    decoded_first = []
    for word in words:
        decoded = layout(word)
        literal_known = _known(normalize(word), lexicon)
        decoded_known = _known(normalize(decoded), lexicon)
        literal_first.append(decoded if decoded_known and not literal_known else word)
        decoded_first.append(word if literal_known and not decoded_known else decoded)
    candidates = dict.fromkeys(
        normalize(" ".join(sequence)) for sequence in (words, literal_first, decoded_first)
    )
    chosen = max(candidates, key=lambda phrase: _support(phrase, lexicon))
    return tuple(correct(word, lexicon) for word in chosen.split())
