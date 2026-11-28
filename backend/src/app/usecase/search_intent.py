import asyncio
from collections.abc import Callable
from dataclasses import asdict

from app.domain.catalog_identity import catalog_key
from app.domain.license_constraints import LicenseConstraints
from app.domain.normalization import normalize
from app.domain.search import CorrectedQuery, Intent, SearchCatalog
from app.domain.search_alias import SearchAlias, alias_intent
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.online_search import Trace


async def resolve_intent(
    query: str,
    constraints: LicenseConstraints,
    catalog: SearchCatalog,
    infer: Callable[[str, SearchCatalog], Intent],
    uow: UnitOfWorkFactory,
    preview_alias: SearchAlias | None,
    trace: Trace,
) -> tuple[Intent, CorrectedQuery | None]:
    retrieval_query = constraints.retrieval_query(query) if constraints.explicit else query
    intent = await asyncio.to_thread(infer, retrieval_query or query, catalog)
    correction = intent.corrected_query
    if correction is not None and constraints.explicit:
        correction = (
            None
            if normalize(retrieval_query) == normalize(correction.text)
            else (await asyncio.to_thread(infer, query, catalog)).corrected_query
        )
    key = catalog_key(query)
    async with uow() as tx:
        alias_id = await tx.lexicon.accepted_family(key)
    if preview_alias and preview_alias.key == key:
        alias_id = preview_alias.family_id
    intent = alias_intent(intent, alias_id, catalog)
    trace(
        "intent",
        normalized=intent.normalized,
        confidence=intent.confidence,
        alias_family=alias_id,
        dictionary_form=intent.dictionary_form,
        corrections=[asdict(edit) for edit in intent.correction_decisions],
    )
    return intent, correction
