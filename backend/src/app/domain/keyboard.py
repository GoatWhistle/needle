import re
from collections import Counter
from string import ascii_lowercase

from rapidfuzz import process
from rapidfuzz.distance import DamerauLevenshtein

from app.domain.catalog_identity import catalog_key
from app.domain.lexicon import Lexicon, correct
from app.domain.normalization import is_known_cyrillic_word, layout, normalize, transliterate
from app.domain.search import CorrectedQuery, CorrectionDecision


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


def _cross_script(source: str, target: str) -> bool:
    return bool(
        (re.search("[а-яё]", source) and re.search("[a-z]", target))
        or (re.search("[a-z]", source) and re.search("[а-яё]", target))
    )


def _correct_word(word: str, lexicon: Lexicon) -> str:
    fixed = correct(word, lexicon)
    if fixed != word or _known(word, lexicon) or not re.fullmatch("[а-яё]{4,}", word):
        return fixed
    latin = transliterate(word)
    candidate = correct(latin, lexicon)
    if candidate.strip(ascii_lowercase) == "" and _known(candidate, lexicon):
        return candidate
    if len(latin) >= 8:
        nearby = process.extractOne(
            latin,
            (
                term
                for term in lexicon.words
                if term.startswith(latin[:2]) and term.strip(ascii_lowercase) == ""
            ),
            scorer=DamerauLevenshtein.distance,
            score_cutoff=2,
        )
        if nearby:
            return nearby[0]
    return word


def _phrase_words(phrase: str, surface: list[str], lexicon: Lexicon) -> tuple[str, ...]:
    words = tuple(phrase.split())
    fixed = tuple(_correct_word(word, lexicon) for word in words)
    if len(words) < 2 or phrase in lexicon.terms:
        return fixed
    latin = tuple(transliterate(word) for word in surface)
    if (
        len(latin) == len(words)
        and latin != words
        and not any(lexicon.names[i] == words for i in lexicon.words.get(words[0], ()))
        and any(lexicon.names[i] == latin for i in lexicon.words.get(latin[0], ()))
    ):
        return latin
    for index, word in enumerate(words):
        if fixed[index] == word or not word.isalpha() or len(word) < 4:
            continue
        for j in range(len(word) - 1):
            swapped = word[:j] + word[j : j + 2][::-1] + word[j + 2 :]
            if swapped == fixed[index]:
                continue
            trial = (*fixed[:index], swapped, *fixed[index + 1 :])
            if _support(" ".join(trial), lexicon) > _support(" ".join(fixed), lexicon):
                fixed = trial
    return fixed


def _exact(phrase: str, lexicon: Lexicon) -> bool:
    words = tuple(phrase.split())
    if not words:
        return False
    if phrase in lexicon.terms:
        return True
    matches = [i for i in lexicon.words.get(words[0], ()) if lexicon.names[i] == words]
    return len(matches) == 1


def _layout_reading(
    words: list[str], lexicon: Lexicon, decisions: list[CorrectionDecision]
) -> tuple[str, list[str]]:
    literal_first = []
    decoded_first = []
    for word in words:
        decoded = layout(word)
        literal_known = _known(normalize(word), lexicon)
        decoded_known = _known(normalize(decoded), lexicon)
        literal_first.append(decoded if decoded_known and not literal_known else word)
        decoded_first.append(word if literal_known and not decoded_known else decoded)
    candidates: dict[str, list[str]] = {}
    for sequence in (words, literal_first, decoded_first):
        candidates.setdefault(normalize(" ".join(sequence)), sequence)
    for chosen in sorted(candidates, key=lambda p: _support(p, lexicon), reverse=True):
        edits = [
            (raw, proposal)
            for raw, proposal in zip(words, candidates[chosen], strict=True)
            if raw != proposal
        ]
        guarded = [
            (a, b)
            for a, b in edits
            if any(is_known_cyrillic_word(w) for w in catalog_key(a).split())
        ]
        if not guarded or _exact(chosen, lexicon):
            decisions.extend(
                CorrectionDecision(
                    original=a, proposed=b, kind="layout", accepted=True, reason="catalog_evidence"
                )
                for a, b in edits
            )
            return chosen, candidates[chosen]
        decisions.extend(
            CorrectionDecision(
                original=a, proposed=b, kind="layout", accepted=False, reason="known_word"
            )
            for a, b in guarded
        )
    return normalize(" ".join(words)), words


def interpret_words(
    text: str, lexicon: Lexicon, decisions: list[CorrectionDecision]
) -> tuple[tuple[str, ...], CorrectedQuery | None]:
    words = re.split(r"[\s-]+", text.strip().casefold())
    chosen, source = _layout_reading(words, lexicon, decisions)
    surface_words = catalog_key(" ".join(source)).split()
    result = _phrase_words(chosen, surface_words, lexicon)
    original = chosen.split()
    protected = {
        i
        for i, (raw, proposed) in enumerate(zip(original, result, strict=True))
        if raw != proposed and is_known_cyrillic_word(raw)
    }
    allow_protected = (
        len(result) > 1
        and bool(protected)
        and len(surface_words) == len(result)
        and all(
            _cross_script(surface_words[i], result[i])
            and transliterate(surface_words[i]) == result[i]
            for i in protected
        )
        and _exact(" ".join(result), lexicon)
    )
    kept = list(result)
    for i, proposed in enumerate(result):
        raw = original[i]
        if raw == proposed:
            continue
        accepted = i not in protected or allow_protected
        decisions.append(
            CorrectionDecision(
                original=raw,
                proposed=proposed,
                kind="transliteration" if _cross_script(raw, proposed) else "spelling",
                accepted=accepted,
                reason="catalog_evidence" if accepted else "known_word",
            )
        )
        if not accepted:
            kept[i] = raw
    result = tuple(kept)
    if source != words:
        return result, CorrectedQuery(text=" ".join(source), kind="layout")
    surface = catalog_key(text).split()
    changes = {
        word: fixed for word, fixed in zip(chosen.split(), result, strict=True) if word != fixed
    }
    if changes:
        display = " ".join(changes.get(normalize(word), word) for word in surface)
        if all(_cross_script(word, fixed) for word, fixed in changes.items()):
            return result, CorrectedQuery(text=display, kind="transliteration")
        return result, CorrectedQuery(text=display, kind="spelling")
    display_words = [
        canonical if _cross_script(word, canonical := normalize(word)) else word for word in surface
    ]
    if display_words != surface:
        return result, CorrectedQuery(text=" ".join(display_words), kind="transliteration")
    return result, None
