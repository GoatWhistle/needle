from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

from app.domain.search import SearchCatalog, Term
from app.repository.index.terms import DocumentKey, family_keys, term_key


@dataclass(slots=True)
class _Node:
    children: dict[str, _Node] = field(default_factory=dict)
    targets: set[DocumentKey] | None = None


class _PrefixTree:
    def __init__(self) -> None:
        self._root = _Node()

    def insert(self, key: str, target: DocumentKey) -> None:
        node = self._root
        for char in key:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _Node()
            node = child
        if node.targets is None:
            node.targets = {target}
        else:
            node.targets.add(target)

    def prefixes(self, prefix: str) -> Iterator[tuple[DocumentKey, bool]]:
        node = self._root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return
            node = child
        yield from ((target, True) for target in node.targets or ())
        for child in node.children.values():
            yield from ((target, False) for target in self._descendants(child))

    def near_prefixes(self, prefix: str) -> Iterator[DocumentKey]:
        first = list(range(len(prefix) + 1))
        stack = [(self._root, first, first, "")]
        while stack:
            node, previous, before_previous, previous_char = stack.pop()
            for char, child in node.children.items():
                current = [previous[0] + 1]
                for i, expected in enumerate(prefix, start=1):
                    cost = min(
                        current[-1] + 1, previous[i] + 1, previous[i - 1] + (char != expected)
                    )
                    if i > 1 and char == prefix[i - 2] and previous_char == expected:
                        cost = min(cost, before_previous[i - 2] + 1)
                    current.append(cost)
                if current[-1] <= 1:
                    yield from self._descendants(child)
                elif min(current) <= 1:
                    stack.append((child, current, previous, char))

    def _descendants(self, node: _Node) -> Iterator[DocumentKey]:
        stack = [node]
        while stack:
            current = stack.pop()
            yield from current.targets or ()
            stack.extend(current.children.values())


class PrefixIndex:
    def __init__(self, catalog: SearchCatalog, normalize: Callable[[str], str]) -> None:
        self._catalog = catalog
        self._normalize = normalize
        self._family_ids = {
            key: tuple(
                family_id for family_id in ids if catalog.families[family_id].available_count
            )
            for key, ids in family_keys(catalog).items()
        }
        self._names = _PrefixTree()
        for family in catalog.families.values():
            key: DocumentKey = ("family", str(family.id))
            if self._family_ids[key]:
                self._insert(self._names, family.name, key, suffixes=True)
        for category in catalog.categories.values():
            key = ("category", str(category.id))
            if self._family_ids.get(key):
                self._insert(self._names, category.name, key, suffixes=True)
        self.replace_terms(catalog.terms.values())

    def replace_terms(self, terms: Iterable[Term]) -> None:
        aliases = _PrefixTree()
        for term in terms:
            key = term_key(term)
            if self._family_ids.get(key):
                self._insert(aliases, term.normalized, key, suffixes=False)
        self._aliases = aliases

    def families(self, prefix: str, limit: int) -> list[int]:
        queries = self._forms(prefix)
        if limit <= 0 or not queries:
            return []
        priorities: dict[int, int] = {}
        aliases = self._aliases
        for query in queries:
            for tree, priority in ((self._names, 0), (aliases, 1)):
                for target, exact in tree.prefixes(query):
                    self._score(target, priority + (0 if exact else 2), priorities)
        if len(priorities) < limit:
            for query in queries:
                if len(query) >= 4:
                    for tree, priority in ((self._names, 4), (aliases, 5)):
                        for target in tree.near_prefixes(query):
                            self._score(target, priority, priorities)

        return sorted(
            priorities,
            key=lambda family_id: (
                priorities[family_id],
                -self._catalog.families[family_id].popularity,
                family_id,
            ),
        )[:limit]

    def _score(self, target: DocumentKey, priority: int, priorities: dict[int, int]) -> None:
        target_priority = priority + (0 if target[0] == "family" else 1)
        for family_id in self._family_ids[target]:
            priorities[family_id] = min(priorities.get(family_id, target_priority), target_priority)

    def _forms(self, value: str) -> set[str]:
        return {
            normalized
            for form in (value, self._normalize(value))
            if (normalized := " ".join(form.casefold().split()))
        }

    def _insert(self, tree: _PrefixTree, value: str, key: DocumentKey, *, suffixes: bool) -> None:
        for form in self._forms(value):
            tree.insert(form, key)
            if suffixes:
                words = form.split()
                for start in range(1, len(words)):
                    tree.insert(" ".join(words[start:]), key)
