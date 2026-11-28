import re
from dataclasses import dataclass, replace

from app.domain.catalog_phrase import named_catalog_phrase
from app.domain.category_intent import capable_families
from app.domain.category_offer import offer_serves_scope
from app.domain.category_scope import ScopeMatch
from app.domain.grounding import grounded_intent
from app.domain.inference import JsonSchema
from app.domain.license_constraints import check_license
from app.domain.normalization import normalize
from app.domain.result_quality import OfferFit, ResultQuality, assess_quality
from app.domain.search import Intent, SearchCatalog, SearchFamily
from app.usecase.interface.tasks import Rewrite
from app.usecase.search_results import SearchResult


def stage(result: SearchResult, name: str) -> JsonSchema:
    return next((s for s in result.trace.get("steps", ()) if s.get("name") == name), {})


@dataclass(frozen=True, slots=True)
class Evidence:
    original: Intent
    scopes: tuple[str, ...]
    cards: tuple[SearchFamily, ...]
    dual_channel: frozenset[int]
    all_unavailable: bool

    @classmethod
    def read(cls, initial: SearchResult, catalog: SearchCatalog) -> "Evidence":
        intent = initial.intent
        _, vendor = named_catalog_phrase(
            initial.query, catalog, decisions=intent.correction_decisions
        )
        if vendor:
            intent = replace(intent, vendor=vendor)
        channels = stage(initial, "hybrid_retrieval")
        nominated = stage(initial, "category_scope").get("nominated", ())
        choices = [m.id for m in intent.scopes] or nominated
        reviewed = {s.id for s in catalog.scopes}
        scopes = tuple(dict.fromkeys(c for c in choices if c in reviewed))[:8]
        ranked = channels.get("fused_ids", ())
        scope_ids = [
            fid
            for match in intent.scopes
            for fid in capable_families(match, catalog, replacement=intent.explicit_replacement)
        ]
        members = set(scope_ids)
        if intent.scopes:
            ids = dict.fromkeys([*(i for i in ranked if i in members), *scope_ids])
        else:
            members = {
                c.family_id for s in catalog.scopes if s.id in scopes for c in s.capabilities
            }
            ids = dict.fromkeys(i for i in ranked if i in members)
        cards = tuple(catalog.families[i] for i in ids if i in catalog.families)[:12]
        if not cards:
            scopes = ()
        dual = frozenset(channels.get("lexical_ids", ())).intersection(
            channels.get("semantic_ids", ())
        )
        return cls(
            intent, scopes, cards, dual, bool(stage(initial, "ranking").get("all_unavailable"))
        )

    def quality(self, result: SearchResult, catalog: SearchCatalog, enabled: bool) -> ResultQuality:
        roles: dict[tuple[str, int], set[str]] = {}
        for scope in catalog.scopes:
            if scope.id in self.scopes:
                for cap in scope.capabilities:
                    roles.setdefault((scope.id, cap.family_id), set()).add(cap.role)
        matches = self.original.scopes or tuple(
            ScopeMatch(s, None, None, None, "nomination") for s in self.scopes
        )
        offers = []
        for group in result.groups:
            for product in group.products:
                constraints = self.original.constraints
                if product.product_type == "software":
                    constraints = constraints.for_software()
                checks = check_license(constraints, product.position_name, product.attributes)
                sku_matches = any(
                    offer_serves_scope(m, product.position_name, role)
                    for m in matches
                    if (role := roles.get((m.id, product.family_id)))
                )
                applicable = any((m.id, product.family_id) in roles for m in matches)
                wrong_role = applicable and not sku_matches
                offers.append(
                    OfferFit(
                        product.family_id,
                        product.position_id,
                        product.available and product.price_kopecks > 0,
                        not wrong_role and all(c.state == "verified" for c in checks),
                        wrong_role or any(c.state == "mismatch" for c in checks),
                        product.role in ("exact", "replacement", "unpriced", "requested"),
                    )
                )
        return assess_quality(
            self.original,
            catalog,
            tuple(offers),
            self.scopes,
            self.dual_channel,
            enabled=enabled,
            all_unavailable=self.all_unavailable,
        )

    def ground(self, raw: str, proposal: Rewrite, catalog: SearchCatalog) -> Intent | None:
        if not proposal.text.strip() or len(proposal.text) > 256:
            return None
        if proposal.scope_id is not None and proposal.scope_id not in self.scopes:
            return None
        required = re.findall(r"\d+(?:[.,]\d+)*", raw)
        rewritten = re.findall(r"\d+(?:[.,]\d+)*", proposal.text)
        if sorted(required) != sorted(rewritten):
            return None
        if (
            re.search(r"\b(?:не|без|кроме|исключая|not|without|except|no)\b", raw, re.IGNORECASE)
            and raw.casefold() != proposal.text.casefold()
        ):
            return None
        original = self.original
        matches = original.scopes
        if proposal.scope_id and not matches:
            domestic = bool(
                {"отечественный", "российский", "domestic", "импортозамещение"}
                & set(normalize(raw).split())
            )
            matches = (
                ScopeMatch(
                    proposal.scope_id,
                    None,
                    original.family_id,
                    "domestic" if domestic else None,
                    "retrieval_nomination",
                    original.vendor,
                ),
            )
        candidates = self.cards
        if matches:
            allowed = {
                i
                for m in matches
                for i in capable_families(m, catalog, replacement=original.explicit_replacement)
            }
            candidates = tuple(f for f in candidates if f.id in allowed)
        if proposal.family_id is not None:
            candidates = tuple(f for f in candidates if f.id == proposal.family_id)
        if not matches and proposal.family_id is None:
            return None
        if original.explicit_replacement:
            candidates = tuple(
                f for f in candidates if f.id != original.family_id and f.vendor != original.vendor
            )
        verification = replace(
            original,
            attributes=(),
            vendor=None if original.explicit_replacement else original.vendor,
            family_id=None if original.explicit_replacement else original.family_id,
        )
        grounded = grounded_intent(
            raw,
            verification,
            replace(verification, normalized=proposal.text, family_id=proposal.family_id),
            candidates,
        )
        if grounded is None:
            return None
        return replace(
            original,
            normalized=grounded.normalized,
            scopes=matches,
            family_id=original.family_id if original.explicit_replacement else grounded.family_id,
        )
