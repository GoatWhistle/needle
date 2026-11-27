from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

from app.domain.catalog_identity import catalog_key
from app.domain.normalization import alias_surfaces, layout, transliterate
from app.domain.search import SearchCatalog, Term
from app.repository.index.terms import DocumentKey, family_keys, term_key

_PRODUCT_NAMES = {"autocad": "autodesk autocad"}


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
                depth = previous[0]
                if depth < 2 and char != prefix[depth]:
                    continue
                current = [depth + 1]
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
            key: tuple(i for i in ids if catalog.families[i].available_count)
            for key, ids in family_keys(catalog).items()
        }
        self._name_words = {i: catalog_key(f.name).split() for i, f in catalog.families.items()}
        self._names = _PrefixTree()
        self._brands = _PrefixTree()
        self._canonical: dict[str, set[DocumentKey]] = {}
        self._official: dict[str, set[DocumentKey]] = {}
        for family in catalog.families.values():
            key: DocumentKey = ("family", str(family.id))
            self._insert(self._names, family.name, key, suffixes=True)
            vendor: DocumentKey = ("vendor", family.vendor.casefold())
            for label in (family.vendor, family.vendor_name):
                for form in self._forms(label):
                    self._brands.insert(form, vendor)
                    for word in {form, *form.split()}:
                        self._canonical.setdefault(word, set()).add(vendor)
            for form in self._forms(family.name):
                vendor_forms = self._forms(family.vendor_name) | self._forms(family.vendor)
                for label in vendor_forms:
                    if form.startswith(label + " "):
                        self._official.setdefault(form[len(label) + 1 :], set()).add(key)
                self._official.setdefault(form, set()).add(key)
                for token in {form, *form.split()}:
                    self._canonical.setdefault(token, set()).add(key)
        for category in catalog.categories.values():
            key = ("category", str(category.id))
            if self._family_ids.get(key):
                self._insert(self._names, category.name, key, suffixes=True)
        self.replace_terms(catalog.terms.values())

    def replace_terms(self, terms: Iterable[Term]) -> None:
        aliases = _PrefixTree()
        for term in terms:
            key = term_key(term)
            if key in self._family_ids:
                for form in (term.normalized, term.surface):
                    self._insert(aliases, form, key, suffixes=False)
        preferred = _PrefixTree()
        for surface, canonical in alias_surfaces():
            targets = self._canonical.get(canonical, set())
            vendors = {target for target in targets if target[0] == "vendor"}
            qualified = self._official.get(_PRODUCT_NAMES.get(canonical, canonical))
            for target in vendors or qualified or self._official.get(canonical) or targets:
                preferred.insert(surface, target)
        self._preferred = preferred
        self._aliases = aliases

    def families(self, prefix: str, limit: int) -> list[int]:
        queries = self._forms(prefix)
        if limit <= 0 or not queries:
            return []
        raw = " ".join(prefix.casefold().split())
        queries.add(layout(raw))
        if sum("а" <= c <= "я" for c in raw) >= 3:
            queries.add(transliterate(raw))
        priorities: dict[int, int] = {}
        for query in queries:
            for target, exact in self._preferred.prefixes(query):
                self._score(target, 1 if exact else 3, priorities, named=True)
        preferred = bool(priorities)
        if not preferred:
            for query in queries:
                for tree in (self._aliases, self._brands):
                    for target, exact in tree.prefixes(query):
                        self._score(target, 1 if exact else 3, priorities, named=True)
        brand_matches = bool(priorities)
        for query in queries:
            for target, exact in self._names.prefixes(query):
                if brand_matches and not exact:
                    continue
                if not preferred or (target[0] == "family" and int(target[1]) in priorities):
                    self._score(target, 0 if exact else 4, priorities, named=exact)
        if not brand_matches and len(priorities) < limit / 2:
            for query in queries:
                if len(query) >= 4:
                    for tree in (self._names, self._aliases, self._brands):
                        for target in tree.near_prefixes(query):
                            if target[0] != "category":
                                self._score(target, 6, priorities)
        forms = tuple({*queries, *(transliterate(q) for q in queries if len(q) >= 3)})

        def order(family_id: int) -> tuple[int, int, int, float, int]:
            words = self._name_words[family_id]
            name_match = 2
            if brand_matches and words:
                if words[0].startswith(forms):
                    vendor = self._catalog.families[family_id].vendor
                    name_match = -int("".join(words).startswith(vendor))
                elif any(word.startswith(forms) for word in words[1:]):
                    name_match = 1
            return (
                priorities[family_id],
                name_match,
                len(words) if name_match < 2 else 0,
                -self._catalog.families[family_id].popularity,
                family_id,
            )

        return sorted(priorities, key=order)[:limit]

    def _score(
        self, target: DocumentKey, priority: int, scores: dict[int, int], *, named: bool = False
    ) -> None:
        ids = self._family_ids[target]
        if named and target[0] == "family":
            ids = (int(target[1]),)
        for family_id in ids:
            score = priority + (target[0] == "category")
            scores[family_id] = min(scores.get(family_id, score), score)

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
