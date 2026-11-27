# Implementation plan v1

What we build: [solution](solution.md). Terms:
[glossary](../docs/glossary.md). Entities and rules R1–R8: [domain-model](domain-model.md).
Tables: [schema](schema.md). Decisions: [ADR 0001](../docs/adr/0001-llm-task-ports.md) and
[ADR 0002](../docs/adr/0002-postgres-with-in-process-indexes.md).

One agent implements backend and frontend together. It writes the API contract in `docs/api.md`
as it goes and decides fields and endpoints itself within this plan.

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

## E0. Skeleton and data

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

## E1. Search without LLM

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

## E1b. Top-4 fill rule from the case chat

Added after the customer's answer in the case chat on 26.11
([answer](https://t.me/c/5814596989/75), items 1–5, 7, 9; summary in
`brief/telegram-case-summary.md`). Rules R1, R4 and R8 in [domain-model](domain-model.md) are
updated. Do this before continuing E3; it does not depend on the LLM.

- **Fill order** (`domain/assembly.py`): exact matches with a price → replacements with a price →
  compatible complements. Families without stock or price appear, clearly labelled, only when no
  suitable priced result exists at all. Four distinct families;
  positions of one family take one slot. Every result carries its role: exact, replacement,
  complement, unpriced. An unpriced family never stands above a priced one.
- **Compatibility** (`domain/upsell.py`): a complement takes a top-4 slot only if an upsell rule
  links the categories and its OS, platform and version attributes cover those of the searched
  family. Attributes come from feed `param` and, after E3.2, from enrichment. When there is nothing
  to compare, the result is "not verified": it stays in the "completes the solution" block and
  takes no slot. This is an assumption; the chat question about missing compatibility data is
  unanswered ([message 77](https://t.me/c/5814596989/77)).
- **Trace and API:** the role and, for a complement, the compatibility reason (which attributes
  matched) go into the trace and the search response. The UI labels complements and unpriced
  results.
- **Journal** (`domain/journal.py`): R8 as updated. A failed search has no priced exact match or
  replacement. A shortfall, counted separately, is a top 4 with fewer than four priced exact
  matches and replacements.
- **Evaluation:** before the run, add the fill-rule metric definition to
  `docs/validation-plan.md`. Report "4 families filled" broken down by role. "Acceptable in top 4"
  counts only exact matches and replacements. Also report the share of complements with a verified
  compatibility reason, and list every complement pair for manual review. Run on the unchanged
  `eval-set-v1` and publish it next to run 1 in `docs/evidence.md`; run 1 is not rewritten.

**Done:** no result set shows an unpriced family while a suitable priced one exists; every complement in a top 4 has
a compatibility reason in its trace; the fill-rule run is published with the per-role breakdown.

## E2. Interface

- Use the user-selected [Needle design system](../docs/design-system.md), the existing frontend
  tokens and shared components. The catalogue at `/design-system` is the implementation reference.
- API types via `npm run api:types` from the backend OpenAPI; requests through TanStack Query.
- `pages/search`: search bar with suggestions and products, results with groups and clarifications,
  results with representative and variant count, blocks, "out of stock" and "synthetic" labels,
  trace panel.
- `pages/staff`: top queries, share of empty results and shortfalls, list of failed searches,
  evaluation run table against the store and plain BM25.
- Copy only in `src/shared/i18n/locales/{ru,en}/` dictionaries, RU by default.
- Checks: `break-ui` on long names and empty results, 375 and 1440 px, both themes, both languages.

**Done:** demo steps 1–4 pass in the browser on the Compose stand without keys.

## E3. Quality and agent

Items in order; each can be cut without breaking the previous ones.

1. **LLM tasks.** Ports `IntentParser`, `CandidateJudge`, `FamilyEnricher`, `FailureAnalyst`.
   Implementations in `adapter/intent/llm.py`, `adapter/judge/llm.py`, `adapter/enrichment/llm.py`,
   `adapter/analyst/llm.py` on top of `LanguageModel`; transport is `adapter/llm/codex_agent.py`.
   Timeout, cache in `llm_cache`, domain fallback, model and tokens in the trace.
   Selected via `LANGUAGE_MODEL` in `settings.py`, wired in `main.py`.
2. **Enrichment.** Extract the compatibility attributes from E1b (OS, platform, version). Use case `EnrichFamilies`: batches of 10–20 families, bounded concurrency,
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

## E4. Submission

- HTTPS stand from Compose, full scenario check on the stand, status recorded in `docs/evidence.md`.
- `cost-template.xlsx`: model call rows with tokens from the run 2 log, prices from the API price
  list with a date, a note about the Codex subscription and one-off enrichment. Link without auth.
- `README.md`, `docs/running.md`, `docs/architecture.md`, `docs/limitations.md`,
  `docs/dependencies.md` (models and libraries with licenses), `docs/for-jury.md`.
- Video up to 3 minutes in one take following the demo scenario (`video-script`, `pitch-video`).
- Texts for the six form sections (`submission-texts`), `bash .claude/scripts/strip-ai.sh` in
  preview mode.

## E5. Working product

Added after the local E0–E4 review on 26.11. The goal is a complete product: one command brings up
a good website with search and analytics, backed by a live model. Submission materials (video,
cost sheet, form texts, public stand, push) are out of scope: do not work on them, do not delete
them. Items in order.

1. **Cleanup.**
   - Remove every worktree whose branch is merged into `feat/smart-search`, then delete those local
     branches. List unmerged worktrees and branches with what they contain and ask the user before
     touching them.
   - Inspect each stash. Drop it if its changes are already in `feat/smart-search`; otherwise show
     the user what it holds.
   - Stop and remove leftover test containers and volumes. Keep one main Compose stand.
   - From now on: at most two subagents at a time, and each worktree is removed right after its
     branch is merged.
2. **Search quality, without the model.**
   - Empty results: 11 of 64 in runs 1 and 2. A missing product gets replacements from its category
     or vendor line. A multi-word query in the wrong keyboard layout is converted word by word.
   - "4 available families": it fell from 68.8% in run 1 to 59.4% in run 2, and from 9 to 6 of 10 on
     customer queries. Find which rule causes it and fix it within R1–R4.
   - Clarification groups for «сервер» and «облако» carry their category ids so they match the
     labels (currently 0/2).
   - **Run 3** on the unchanged `eval-set-v1`, without the model, next to runs 1 and 2.
3. **Live model in the running product.** The user authorised live calls through the local Codex
   login.
   - The Compose stand uses the live model when the login is available and falls back to rules
     when it is not; startup logs and the trace say which mode is active. Mount or pass the login so
     the backend container can reach it; never copy credentials into the image or the repository.
   - Use an empty or separate cache namespace for measurement so answers are live.
   - **Run 4** on `eval-set-v1` on the same build as run 3, with the live model. Compare with run 3
     query by query: where the model helped, where it hurt, where it fell back. Record calls per
     query, timeouts, fallback rate, tokens and latency per task.
   - The analyst runs on the synthetic cohort with the live model; its proposals appear on the
     staff screen with their verification.
   - Publish the results as they come out, including a loss or a failure to run.
4. **The website.** Buyer search and staff analytics read as one finished product, not a set of
   demo screens.
   - One entry point with clear navigation between the storefront search and the staff area.
   - Every state is designed: empty, loading, error, shortfall, unavailable offer, clarification,
     long names, live model vs rules.
   - Run `frontend-audit` and `break-ui` and fix what they find. Check 375 and 1440 px, both themes,
     both languages.
5. **Honesty in the product.** The trace and the staff screen show for every model step whether it
   was live, cached or rules. Docs that describe the model name the mode it ran in.

**Done:** from a clean clone, `docker compose up` brings up the site; the user opens it in a browser
and can search with suggestions, see results, trace and variants, open analytics, run the analyst
and accept a proposal, with the live model on and with it off. Runs 3 and 4 are published. The
agent leaves the stand running and reports its URL and the exact start command.

## P2 — after P0 and P1 are done

Vendor relations with sources ("compatible" block), comparison of 3–4 families for a general
category query, hardware clustering through the model.

## If scope has to shrink

- Cut E3 items in this order: 7, 4, 3. Then P2 is not started.
- The analyst agent (E3.6) is cut last: the agency criterion rests on it.
- E4 is never cut: without the stand, video and description there is no submission.

## Demo scenario

1. Type «касп», check the first suggestion, then submit «rfcgthcrbq» and retry its literal spelling.
2. Search «астра линукс воронеж». Inspect the first licence and the responsive variants sheet. Filter by edition, append twenty offers, expand one offer's characteristics.
3. Search «автокад», then «замена microsoft office». Check the unavailable source, available CAD replacements and exclusion of the named office suite.
4. Select an SMB profile and search «сервер». Compare the hardware suppliers and prices. Open the trace, read total duration, then use Demo to change model mode.
5. Staff overview: compare the frozen benchmark with the synthetic cohort. Select one failure cluster for analysis. Inspect observed queries, candidate checks and recorded rejected attempts. Accept a verified synonym only on a demonstration database.
6. Open Runs and compare the current frozen sample with the store snapshot and BM25. Use the published paired reports for individual task queries.
