# Assortment gap review — agent brief

Branch `feat/assortment-gaps`, worktree `../needle-assortment-gaps`, base `feat/smart-search` at
`e70eeb4`. Work only in this worktree.

## Why

The customer FAQ says verbatim: «контент-менеджер видит, каких товаров не хватает в каталоге»
(`brief/sources/faq.txt:49`). The organizers state analytics weighs the same as search
(`brief/QA.md:46`); the track is «Аналитик данных». Today the staff cabinet groups failed queries,
but the "known absence" label comes from pre-labelled demo cases (`absent_cases` keyed by
`traffic_case` in `usecase/analysis.py` and `usecase/activity.py`). An empty result does not prove
the product is missing from the feed. This feature lets a staff member finish the work: decide,
record the basis, and hand confirmed gaps to the category manager.

## Scenario (the definition of done)

1. On the storefront, search for something the feed does not carry. Within a minute the query
   appears in a failure group in the staff cabinet. No reseeding, no pre-labelled case.
2. The staff member opens the group and sees: customer formulations, number of distinct sessions,
   follow-up searches and clicks after the failure, and a suggested outcome from the existing
   catalog check (the search `absence` result and `domain/category_results.py`), clearly labelled
   as a suggestion with its evidence.
3. They choose one outcome and write a short basis:
   - «товар есть» — the product is in the feed but search missed it. Pick the family; this creates
     a synonym proposal in the existing proposal queue (`/proposals`). It is not a gap.
   - «товара нет в фиде» — a confirmed gap.
   - «недостаточно данных» — stays open.
4. Confirmed gaps form a list for the category manager, exportable as CSV with Russian headers:
   group, example queries, period, distinct sessions, searches, basis, decided at.
5. After a backend restart the decision is still there and still in the export.

## Scope

Backend:
- Migration for decisions, append-only: group key, outcome (`present`, `absent_in_feed`,
  `insufficient_data`), basis, optional family id for `present`, decided at. The latest row per
  group is current; earlier rows are history.
- Use case and endpoints: group detail, record decision, list confirmed gaps, CSV export. Reuse the
  existing cluster, follow-up and proposal code; no second proposal mechanism.
- Staff decisions and live catalog checks replace `absent_cases` as the source of the "absent"
  status and of the absent-search metric. Seeded synthetic traffic may stay, but no outcome is
  pre-decided by labels.

Frontend:
- In the existing staff cabinet: group detail with the decision form, and a «Дефицит ассортимента»
  list with the export button. Reuse existing components and tokens. RU and EN through
  dictionaries, RU default. Check 375 and 1440 px, both themes, both languages.

Out of scope and owned by others: the search results component, `absence` in `/search`, jargon
dictionary files and `domain/jargon.py` (the jargon work owns them; read `AbsenceSchema` and
`category_results.py`, do not change them), cost workbook, `../needle-for-server`,
`../needle-blind-review`. No model call is required for this feature.

## Stand: separate ports, +1 from the main stand

The main stand runs on 8080/8000/55432 and must stay untouched. In this worktree create `.env` from
`.env.example` and set:

```
COMPOSE_PROJECT_NAME=needle-gaps
FRONTEND_PORT=8081
BACKEND_PORT=8001
POSTGRES_PORT=55433
API_URL=http://localhost:8001
API_SCHEMA_URL=http://localhost:8001/openapi.json
COMPOSE_PROFILES=
SPEECH_RECOGNIZER=none
LANGUAGE_MODEL=none
```

Before the first start, reuse the downloaded encoder instead of downloading it again:
`docker volume create needle-gaps_model-cache` and copy `needle_model-cache` into it with a
throwaway container (`cp -a /from/. /to/`). Start with
`docker compose up -d --build --wait`. Any dev server or extra service also takes the next free
port (+1) rather than a port in use; check with `lsof -nP -iTCP -sTCP:LISTEN` first. Stop this
stand when done (`docker compose down`, keep volumes).

## Tests: few and targeted

Speed matters more than coverage here. Write only:
- one unit test for the decision rules (latest decision wins, `present` creates a proposal,
  `absent_in_feed` enters the gap list, `insufficient_data` does not);
- one integration test for save → restart-equivalent reload → CSV export.

No frontend unit tests beyond what `npm run verify` already runs. Run checks once at the end:
`uv run ruff check . && uv run mypy . && uv run pytest tests/unit`, the new integration test, and
`npm run verify`. Then walk the scenario above on the stand at http://127.0.0.1:8081 by hand.

## Docs and commits

Record the decision model and why `absent_cases` was retired in `docs/design-decisions.md`; one
short paragraph in `docs/evidence.md` describing the walked scenario with date. Commit by
repository rules: Conventional Commits, English, lowercase subject up to 72 characters, subject
only; the commit hook rejects agent and tool names. One logical change per commit. No push. At
most two subagents, each in its own worktree, removed right after merging.

Before stopping, if `feat/smart-search` moved, merge it in and report conflicts in files owned by
others instead of rewriting their work. Report: commits, checks run and their result, the scenario
walk with screenshots in `work/audits/`, and anything skipped.
