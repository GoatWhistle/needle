import re
from dataclasses import dataclass
from typing import Literal

from app.domain.catalog_identity import catalog_key
from app.domain.lexicon import Lexicon
from app.domain.normalization import normalize
from app.domain.search import (
    PlannedResults,
    RankedFamily,
    ResultGroup,
    SearchCatalog,
    SearchFamily,
    VendorFallback,
)
from app.domain.supplier_selection import select_suppliers


@dataclass(frozen=True, slots=True)
class PurchasePurpose:
    kind: Literal["ecosystem", "missing", "laptop", "server", "server_os", "home", "business"]
    vendor: str | None = None


def identify_purpose(text: str, lex: Lexicon) -> PurchasePurpose | None:
    words = text.split()
    tokens = set(words)
    office = {"бухгалтер", "офисный", "office", "1с", "1c"}
    if tokens & {"ноутбук", "сервер"} and tokens & office:
        return PurchasePurpose("laptop" if "ноутбук" in tokens else "server")
    if tokens & {"1с", "1c"} and "бухгалтерия" in tokens:
        return PurchasePurpose("ecosystem")
    segment: Literal["business", "home", "server_os"]
    if tokens & {"бизнес", "организация", "корпоративный"}:
        segment = "business"
    elif tokens & {"дом", "домашний"}:
        segment = "home"
    elif "сервер" in tokens:
        segment = "server_os"
    else:
        return None
    label = " ".join(
        w
        for w in words
        if w not in {"бизнес", "организация", "корпоративный", "дом", "домашний", "сервер"}
    )
    vendor = lex.suppliers.get(label)
    return PurchasePurpose(segment, vendor) if vendor else None


_GAMING = re.compile(r"\b(?:gaming|игров\w*|rog|legion|alienware|tuf|nitro|predator|raider|omen)\b")
_BUSINESS = re.compile(
    r"\b(?:thinkbook|thinkpad|probook|elitebook|expertbook|latitude|extensa|office|dell (?:technologies )?pro)\b"
)
_ONE_C = re.compile(r"^1[сc]\b")


def _fit(purpose: PurchasePurpose, f: SearchFamily) -> int:
    if purpose.kind == "missing" or (purpose.vendor and f.vendor != purpose.vendor):
        return 0
    if purpose.kind in {"laptop", "server"} and f.product_type != "hardware":
        return 0
    name = catalog_key(f.name)
    if purpose.kind == "ecosystem":
        return (
            12 if _ONE_C.search(name) and "бухгалтер" in name else 2 if _ONE_C.search(name) else 0
        )
    category = normalize(f.category)
    if purpose.kind == "laptop":
        if category != "ноутбук" or _GAMING.search(name + " " + catalog_key(f.description)):
            return 0
        return 8 if _BUSINESS.search(name) else 2
    if purpose.kind == "server":
        if not re.search(r"\b(?:микро)?сервер\b", category) or "рабочая станция" in name:
            return 0
        return 12 if "микросервер" in category else 8 if re.search(r"\b1[xх]\d+", name) else 4
    if f.vendor != purpose.vendor or f.product_type != "software":
        return 0
    if purpose.kind == "server_os":
        return (
            10
            if "операционный система" in category
            and (f.server_edition or "сервер" in normalize(f.description))
            and set(name.split()) & {"linux", "windows", "ос", "unix"}
            else 0
        )
    if purpose.kind == "home":
        return (
            10 + int("для дома" in name)
            if re.search(r"\b(?:home|дома|домашн\w*)\b", name)
            else 5
            if "дом" in category.split()
            else 0
        )
    for score, phrase in (
        (12, "small office security"),
        (11, "endpoint security"),
        (10, "total security"),
    ):
        if phrase in name:
            return score
    return (
        5
        if re.search(r"\b(?:бизнес\w*|организац\w*|business|enterprise)\b", name + " " + category)
        and not re.search(r"поддержк|support|services", name)
        else 0
    )


def purpose_results(purpose: PurchasePurpose, catalog: SearchCatalog) -> PlannedResults:
    scored = [
        (fit, f)
        for f in catalog.families.values()
        if f.available_count and (fit := _fit(purpose, f))
    ]
    fallback = None
    if purpose.kind == "ecosystem":
        exact = [(fit, f) for fit, f in scored if fit >= 10]
        if exact:
            scored = exact
        elif scored:
            fallback = VendorFallback(name="1С", scope="ecosystem")
    elif not scored and purpose.vendor:
        scored = [
            (1, f)
            for f in catalog.families.values()
            if f.available_count and f.vendor == purpose.vendor
        ]
        if scored:
            fallback = VendorFallback(name=scored[0][1].vendor_name, scope="vendor")
    scored.sort(key=lambda item: (-item[0], len(item[1].name), -item[1].popularity, item[1].id))
    ordered: list[RankedFamily] = []
    seen: set[str] = set()
    for fit, f in scored:
        line = next(
            (
                phrase
                for phrase in ("small office security", "endpoint security", "total security")
                if phrase in f.name.casefold()
            ),
            "",
        )
        if line and line in seen:
            fit -= 6
        seen.add(line)
        ordered.append(
            RankedFamily(id=f.id, verdict="substitute" if fallback else "exact", score=fit)
        )
    ordered.sort(key=lambda r: -r.score)
    top = select_suppliers(ordered, catalog, purpose.vendor, prefer_three=purpose.kind == "server")
    return PlannedResults(
        purpose_scoped=True,
        groups=(
            ResultGroup(
                label="results", families=top, shortfall=4 - len(top), vendor_fallback=fallback
            ),
        ),
    )
