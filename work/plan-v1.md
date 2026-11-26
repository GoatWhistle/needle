# Implementation plan v1

Written 2026-11-26 14:00 MSK. What we build: [solution](solution.md). Terms:
[glossary](../docs/glossary.md). Entities and rules R1–R8: [domain-model](domain-model.md).
Tables: [schema](schema.md). Decisions: [ADR 0001](../docs/adr/0001-llm-task-ports.md) and
[ADR 0002](../docs/adr/0002-postgres-with-in-process-indexes.md).

One agent implements backend and frontend together. It writes the API contract in `docs/api.md`
as it goes and decides fields and endpoints itself within this plan.

**Deadline:** full submission by 28.11 10:00 MSK. Feature freeze at 28.11 06:00.

## Execution rules

- Branch `feat/smart-search`. Conventional Commits, one logical change per commit, no body.
- Before writing code, read `backend/AGENTS.md`, the documents in its table, and `frontend/AGENTS.md`.
- Layers follow `backend/ARCHITECTURE.md` strictly. Ports live in `usecase/interface/`, split by
  topic (`storage.py`, `index.py`, `model.py`). Repository DTOs live in `usecase/dto.py`.
- Domain rules are pure functions in `domain/`. `rapidfuzz` and `pymorphy3` are allowed in the
  domain as pure-computation libraries; record this decision in `docs/design-decisions.md`.
- After each stage: `cd backend && uv run ruff check . && uv run mypy . && uv run pytest tests/unit`,
  plus `uv run pytest tests/integration` when storage changes; `cd frontend && npm run verify`.
- Numbers go only into `docs/evidence.md`, with method, sample size and date. Publish bad results
  too. Implemented, tested and verified on the stand are distinct statuses.
- Codex calls run only on manual request. Unit tests use a fake `LanguageModel`.
- The frontend shows only real API responses; a missing endpoint shows an honest error state.
- `brief/` and `work/` are removed at submission. Everything the stand needs lives outside them.
- Subagents: at most two at a time, on model `astra 6.2` or `sol 6.2`. Delegate only bounded tasks
  with explicit path ownership, for example domain unit tests, the store capture or a single page.
  Each subagent works in its own worktree. The main agent owns shared files (`main.py`,
  `settings.py`, `usecase/interface/`, migrations, `docs/api.md`), reviews each result, runs the
  checks and merges it.

## E0. Skeleton and data — 26.11 until 20:00

**Storage**

- A `postgres` (16) service and a one-shot `migrate` service (dbmate) in `docker-compose.yml`.
- Migrations in `backend/migrations/postgres/` per [schema](schema.md): vendor, category, family,
  position, embedding, synonym, upsell_rule, relation, customer, search_log, proposal, llm_cache.
- `repository/postgres/`: connection pool, Unit of Work, repositories for catalog, lexicon,
  upsell rules, customers, search log, proposals and LLM cache.
- `repository/memory/`: the same ports in memory for use case unit tests.

**Data shipped with the stand**

- The feed is copied to `backend/data/feed/` (compressed, with SHA-256), because `brief/` is removed.
- `adapter/feed/yml.py`: streaming feed parser into DTOs.
- Use case `ImportCatalog` and command `backend/scripts/import_feed`: vendors, categories (without
  family nodes and empty leaves), software families by `group_id`, positions, synonyms with
  origin = catalog. Hardware: one position is one family; near-identical names are merged (`rapidfuzz`).
- `adapter/embeddings/bge_m3.py`: implementation of the `Embeddings` port; the `embed` command
  writes vectors into `embedding`.
- `backend/data/upsell_rules.json`: rules from the briefing ("office → antivirus",
  "infrastructure → backup") and for the categories of the 9 sample vendors, each with a reason;
  imported into upsell_rule.
- Synthetic data with a fixed seed: 12–16 buyer profiles across segments, family popularity and
  margin. Synthetic flag in the data.
- A one-shot `seed` service in Compose: import, rules, synthetic data, embeddings from the snapshot
  in `backend/data/embeddings/` (so the stand does not recompute vectors).

**Evaluation set — before the first search run**

- `backend/benchmarks/eval-set-v1.json`: the 10 customer queries with a manual URL → family or
  category mapping. For the MTS vendor URL, any of its three families counts as reference first.
  For the Cyberprotect category URL, accept the vendor-filtered category or a family in that
  exact vendor/category scope. Include 40–60 formulations for the same 9 vendors (inflections, typos, keyboard layout,
  transliteration, jargon, other products of the line, versions); 5–10 about missing and ambiguous
  products. Each case has a reference answer and a set of acceptable families.
- `backend/benchmarks/store-baseline-2026-11-26.json`: the top 4 results of store.softline.ru for
  each query in the set, with URLs and capture time. Captured once through the browser.
- After commit the set is not edited; a change means a v2 file and an entry in
  `docs/validation-plan.md`.

**Done:** `docker compose up` brings up a database with 136,040 positions and 4,413 software
families; the import integration test is green; the set and the store capture are committed.

## E1. Search without LLM — 26.11 20:00 → 27.11 08:00

**Domain** (`domain/`, each file with its own unit tests)

| File | Contents |
|---|---|
| `catalog.py` | Vendor, category, family, position; availability, promotion, representative choice |
| `normalization.py` | Keyboard layout, transliteration, lemmatization, versions and numbers |
| `lexicon.py` | Synonym, typo-tolerant lexicon lookup, uniqueness (R5) |
| `intent.py` | Intent from the lexicon, confidence, validation of model output against the catalog |
| `ambiguity.py` | Entropy over types and categories, clarifications |
| `ranking.py` | Verdict, tiers, segment and signals only within a tier (R7) |
| `assembly.py` | Result assembly R1–R4, cascade, groups, shortfall |
| `upsell.py` | "Completes the solution" and "promotion" blocks |
| `journal.py` | Failed search and reformulation (R8), metrics |
| `evaluation.py` | Set metrics: reference first, acceptable in top 4, 4+ available, empty results |

**Indexes** (`repository/index/`, behind the `TextIndex` and `VectorIndex` ports)

- `bm25.py`: `bm25s`, weighted fields: name > synonyms > vendor > attributes.
- `vector.py`: FAISS over family and category vectors.
- Built from the database at application start. Synonyms are applied at query time (ADR 0002).

**Use cases**

- `Search`: normalization → lexicon → intent → candidates (BM25 + vectors, RRF) → ambiguity →
  ranking → assembly → blocks → search log entry with trace.
- `Suggest`: prefix tree and typo tolerance over lexicon, families and categories; families with an
  available representative and price shown right in the suggestion.
- `RecordInteraction`: click on a result and order.
- `SearchMetrics`: search log metrics for a period, live and synthetic traffic separately.
- `BaselineSearch`: BM25 over name and description without normalization, behind the same search port.

**HTTP** (`controller/`): search, suggestions, search trace, click and order, metrics.
OpenAPI is generated from code; `docs/api.md` describes the sections.

**Evaluation:** `backend/benchmarks/run_eval` calls `Search` and `BaselineSearch` over the set,
compares with the store capture and writes a report. **Run 1** → `docs/evidence.md`.

**Done:** run 1 published as is; every result in the set contains 4+ available families or is
marked as a shortfall; "сервер" yields two clarifications; an e2e search test over HTTP on Postgres.

## E2. Interface — 27.11 08:00 → 15:00

- Before starting: the user picks a style from styles.refero.design (`frontend/AGENTS.md`); the agent
  applies it through `refero-style`. Without a choice, the template's neutral tokens stay.
- API types via `npm run api:types` from the backend OpenAPI; requests through TanStack Query.
- `pages/search`: search bar with suggestions and products, results with groups and clarifications,
  results with representative and variant count, blocks, "out of stock" and "synthetic" labels,
  trace panel.
- `pages/staff`: top queries, share of empty results and shortfalls, list of failed searches,
  evaluation run table against the store and plain BM25.
- Copy only in `src/shared/i18n/locales/{ru,en}/` dictionaries, RU by default.
- Checks: `break-ui` on long names and empty results, 375 and 1440 px, both themes, both languages.

**Done:** demo steps 1–4 pass in the browser on the Compose stand without keys.

## E3. Quality and agent — 27.11 15:00 → 28.11 02:00

Items in order; each can be cut without breaking the previous ones.

1. **LLM tasks.** Ports `IntentParser`, `CandidateJudge`, `FamilyEnricher`, `FailureAnalyst`.
   Implementations in `adapter/intent/llm.py`, `adapter/judge/llm.py`, `adapter/enrichment/llm.py`,
   `adapter/analyst/llm.py` on top of `LanguageModel`; transport is `adapter/llm/codex_agent.py`.
   Timeout, cache in `llm_cache`, domain fallback, model and tokens in the trace.
   Selected via `LANGUAGE_MODEL` in `settings.py`, wired in `main.py`.
2. **Enrichment.** Use case `EnrichFamilies`: batches of 10–20 families, bounded concurrency,
   already enriched families skipped. The 9 sample vendors first, then the rest. The result is
   exported as a snapshot to `backend/data/enrichment/` and seeded on the stand without a model.
3. **Cross-encoder.** `adapter/reranker/bge.py` behind the `Reranker` port, ONNX on CPU. Kept only
   if a run shows a gain.
4. **Segments.** Buyer in the search request, profile switcher on screen, ordering within a verdict
   tier (R6, R7).
5. **Synthetic traffic.** A command generates sessions from set formulations and variations, runs
   them through `Search` and `BaselineSearch` with the synthetic flag → "before and after" on the
   staff screen.
6. **Analyst agent.** Use case `RunAnalysis`: failed searches → clusters → cause → proposal with
   evidence (search before and after, set metrics before and after); on regression no proposal is
   created. Use case `ReviewProposal`: accept or reject; an accepted synonym works immediately.
   Proposal queue on the staff screen.
7. **Astra Linux variants.** Family positions with an attribute filter inside the result.

**Run 2** of the set → `docs/evidence.md` next to run 1, naming the model.

**Done:** demo steps 1–6 pass with `LANGUAGE_MODEL=codex` and without it.

## E4. Submission — 28.11 02:00 → 10:00

- HTTPS stand from Compose, full scenario check on the stand, status recorded in `docs/evidence.md`.
- `cost-template.xlsx`: model call rows with tokens from the run 2 log, prices from the API price
  list with a date, a note about the Codex subscription and one-off enrichment. Link without auth.
- `README.md`, `docs/running.md`, `docs/architecture.md`, `docs/limitations.md`,
  `docs/dependencies.md` (models and libraries with licenses), `docs/for-jury.md`.
- Video up to 3 minutes in one take following the demo scenario (`video-script`, `pitch-video`).
- Texts for the six form sections (`submission-texts`), `bash .claude/scripts/strip-ai.sh` in
  preview mode, last commit by 09:30.

## P2 — only with spare time

Vendor relations with sources ("compatible" block), comparison of 3–4 families for a general
category query, hardware clustering through the model.

## If we fall behind

- E1 not done by 27.11 10:00 → E3 items 3, 4 and 7 are dropped.
- E3 not done by 28.11 02:00 → feature freeze, all time goes to the stand, video and description.
- The analyst agent (E3.6) is cut last: the agency criterion rests on it.

## Demo scenario

1. «астра линукс воронеж» → Astra Linux SE first, representative "Voronezh", 4+ families,
   "completes the solution" block, trace.
2. «сервер» → clarifications "Servers" and "Server software", 4+ in each group.
3. «rfcgthcrbq» (wrong keyboard layout) → Kaspersky; a suggestion with a product while typing.
4. A missing product → replacements; the search lands in failed searches.
5. Staff screen → agent proposal with evidence → accept → the same query finds the product.
6. Run numbers: our search, the store and plain BM25 on the same set.
