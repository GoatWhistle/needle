import re
from collections.abc import Callable, Iterable, Sequence
from typing import Protocol, cast

import numpy as np
from bm25s import BM25  # type: ignore[import-untyped]  # bm25s ships without PEP 561 types.
from numpy.typing import NDArray

from app.domain.search import Hit, SearchCatalog, Term
from app.repository.index.terms import DocumentKey, family_keys, term_key

_ALIASES_WEIGHT = 5.0
_TOKENS = re.compile(r"[^\W_]+")


class _Scorer(Protocol):
    def index(self, corpus: Iterable[list[str]], *, show_progress: bool) -> None: ...
    def get_scores(self, query_tokens_single: list[str]) -> NDArray[np.float32]: ...


def _tokens(value: str) -> list[str]:
    return _TOKENS.findall(value.casefold())


class Bm25Index:
    def __init__(
        self,
        catalog: SearchCatalog,
        normalize: Callable[[str], str],
        *,
        baseline: bool = False,
    ) -> None:
        self._normalize = normalize
        self._baseline = baseline
        families = sorted(catalog.families.values(), key=lambda family: family.id)
        categories = sorted(catalog.categories.values(), key=lambda category: category.id)
        self._documents = [Hit(kind="family", id=family.id, score=0) for family in families]
        self._scorers: list[tuple[float, _Scorer]] = []
        if baseline:
            self._add_field(1, [f"{family.name} {family.description}" for family in families])
            return

        self._documents.extend(
            Hit(kind="category", id=category.id, score=0) for category in categories
        )
        self._add_field(8, [f.name for f in families] + [c.name for c in categories])
        self._add_field(
            3, [f"{f.vendor} {f.vendor_name}" for f in families] + [""] * len(categories)
        )
        self._add_field(
            1,
            [
                " ".join((f.category, f.product_type, *getattr(f, "attributes", ()), f.description))
                for f in families
            ]
            + [""] * len(categories),
        )
        self._target_rows: dict[DocumentKey, tuple[int, ...]] = {
            (document.kind, str(document.id)): (row,)
            for row, document in enumerate(self._documents)
        }
        self._target_rows.update(
            {
                key: tuple(
                    self._target_rows["family", str(family_id)][0] for family_id in family_ids
                )
                for key, family_ids in family_keys(catalog).items()
                if key[0] == "vendor"
            }
        )
        self.replace_terms(catalog.terms.values())

    def replace_terms(self, terms: Iterable[Term]) -> None:
        if self._baseline:
            return
        by_phrase: dict[tuple[str, ...], set[int]] = {}
        for term in terms:
            phrase = tuple(_tokens(self._normalize(term.normalized)))
            rows = self._target_rows.get(term_key(term))
            if phrase and rows:
                by_phrase.setdefault(phrase, set()).update(rows)
        max_length = max(map(len, by_phrase), default=0)
        self._aliases = (
            {phrase: tuple(sorted(rows)) for phrase, rows in by_phrase.items()},
            max_length,
        )

    def search(self, query: str, limit: int) -> list[Hit]:
        if limit <= 0 or not self._documents:
            return []
        tokens = _tokens(query if self._baseline else self._normalize(query))
        if not tokens:
            return []

        scores = np.zeros(len(self._documents), dtype=np.float32)
        for weight, scorer in self._scorers:
            scores += weight * scorer.get_scores(tokens)
        if not self._baseline:
            matched = self._alias_rows(tokens)
            if matched:
                scores[list(matched)] += _ALIASES_WEIGHT

        rows = sorted(np.flatnonzero(scores > 0), key=lambda row: (-scores[row], row))[:limit]
        return [
            Hit(
                kind=self._documents[row].kind, id=self._documents[row].id, score=float(scores[row])
            )
            for row in rows
        ]

    def _add_field(self, weight: float, values: Sequence[str]) -> None:
        corpus = [_tokens(value if self._baseline else self._normalize(value)) for value in values]
        if any(corpus):
            scorer = cast(_Scorer, BM25())
            scorer.index(corpus, show_progress=False)
            self._scorers.append((weight, scorer))

    def _alias_rows(self, tokens: list[str]) -> set[int]:
        aliases, max_length = self._aliases
        rows: set[int] = set()
        for start in range(len(tokens)):
            for length in range(1, min(max_length, len(tokens) - start) + 1):
                rows.update(aliases.get(tuple(tokens[start : start + length]), ()))
        return rows
