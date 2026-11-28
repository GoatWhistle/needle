# Plan: commercial build with LLM search (`feat/for-server`)

Branch `feat/for-server`, cut from `feat/smart-search` at `4785058` (G1 and G2 merged, voice, UX
overhaul). This branch is a separate commercial build. It is not merged back into
`feat/smart-search` and is not the hackathon submission.

## Goal

The storefront search answers through a language model: the model reads the buyer's query, the
catalog search fetches candidates for that reading, the model picks and orders the products, and
the product rules check every picked item before it is shown. Jargon and category queries such as
«винда», «офис», «антивирь», «1с», «мдаемон», «программа для видеозвонков» must return relevant
products that actually exist in the catalog.

Product copy and the trace say plainly that a language model reads the query and selects products.

## Fixed decisions

| # | Decision |
|---|---|
| D1 | Provider comes from `.env` only: `LANGUAGE_MODEL=codex` (default) or `LANGUAGE_MODEL=claude`. No UI switch, no per-request choice. The existing adapters `adapter/llm/codex_agent.py` and `adapter/llm/claude_agent.py` behind the `LanguageModel` port are the two adapters; extend them, do not duplicate them. |
| D2 | Data stays as it is now: the same feed, seed, synthetic buyer profiles and import commands. The owner replaces data later with the existing import commands; document where. |
| D3 | The model never invents products. It selects only from candidate IDs the backend gave it. Unknown, duplicate or out-of-catalog IDs are dropped and logged in the trace. |
| D4 | Every selected item passes the same checks as today (licence conditions, price, availability, merchandising fill). The model cannot override them. |
| D5 | One public search endpoint, `POST /api/v1/search`, same response schema, so the current frontend renders it. `/api/v1/evaluation/search` runs the same pipeline without journal writes. |
| D6 | If the provider is unavailable, times out or returns invalid output, the response is the current rules result with a visible localized notice and a trace reason. No silent failure. `LANGUAGE_MODEL=none` runs rules only. |
| D7 | Server deployment authenticates with provider API keys from `.env`, not a personal login. Local runs may keep the mounted Codex login. Check current SDK docs for the exact variable names. |

## Pipeline

```
query
  └─ rules intent and initial catalog retrieval
  └─ LLM read for every model-enabled search: {task, vendor, product, rewrite, constraints, abstain}
  └─ retrieval: hybrid search on original query ∪ rewrite, plus members of the read task scope (G2)
  └─ candidate cards: up to 40 families, compact (id, name, vendor, category, price from, in stock, one line)
  └─ LLM select: ordered family IDs (up to 8) with a short reason each, or abstain
  └─ ground: keep only candidate IDs, dedupe, apply licence/price/availability checks
  └─ assemble: top four from grounded selection; if fewer than four, fill from rules ranking, marked as fill
  └─ response (same schema) + trace
```

Two model tasks at most per search, with cached responses reused when available. Both go through the existing
`TaskExecutor` path so cache, timeout, token and cost accounting already apply.

## Layout (Clean Architecture)

| Layer | Path | Content |
|---|---|---|
| domain | `domain/query_reading.py` | `QueryReading` value object and validation (task must be a known scope ID, vendor must exist in the catalog, rewrite length bound) |
| domain | `domain/model_selection.py` | `ModelSelection` and `ground_selection(selection, candidates) -> GroundedSelection` with dropped IDs and reasons |
| usecase port | `usecase/interface/tasks.py` | `QueryReader.read(query, catalog_map)` and `CandidateSelector.select(query, reading, cards)` protocols |
| usecase | `usecase/model_search.py` | `ModelSearch.execute`: orchestrates the pipeline, reuses `Search._retrieve`, assembly, licence and merchandising code; returns the existing `SearchResult` |
| adapter | `adapter/intent/read_query.py`, `adapter/intent/select_candidates.py` | Build `StructuredRequest` with JSON schema; system prompts live as text files in `backend/data/model_search/` |
| adapter | `adapter/feed/catalog_map.py` | Compact catalog map for the read prompt: G2 scopes with names and examples, vendor list, top-level categories |
| wiring | `task_runtime.py`, `search_runtime.py`, `main.py` | Build reader and selector from the configured `LanguageModel`; the search route uses `ModelSearch` when a model is configured, rules `Search` otherwise |
| config | `.env.example`, `docker-compose.yml`, `settings.py` | `LANGUAGE_MODEL=codex` default in both files; API key passthrough for both providers; `MODEL_SEARCH_DEADLINE_S` |
| frontend | `features/catalog-search/search-trace.tsx`, locales | RU/EN labels for `model_read`, `model_select`, `ground`; fallback notice; loading state that tells the buyer the selection is in progress |

Files stay under 250 lines; no comments in code; non-obvious behavior goes to
`docs/design-decisions.md`.

## Steps

**S0. Contracts and tests first.** Domain objects, ports and `ground_selection` with unit tests:
unknown ID dropped, duplicate dropped, abstain keeps rules result, fewer than four grounded items
filled and marked, licence mismatch removed even if the model ranked it first. Fake `LanguageModel`
in tests only.

**S1. Read step.** Catalog map adapter, read prompt, JSON schema, reader adapter. The reader receives the original query and catalog map for every hybrid search
with the model enabled. A distinct normalized rewrite triggers a second catalog retrieval.
Invalid task or vendor in the output falls back to rules.

**S2. Select step.** Candidate cards within a fixed token budget, select prompt, selector adapter,
grounding and assembly. Trace records both calls with model ID, tokens, cache status, elapsed ms,
dropped IDs.

**S3. Wiring and config.** `ModelSearch` behind `POST /api/v1/search` and the evaluation route,
fallback per D6, `.env.example` and Compose default `LANGUAGE_MODEL=codex`, API key passthrough per
D7, image built with the LLM dependency group by default on this branch.

**S4. Frontend.** Trace labels, fallback notice and loading state in RU and EN. Check at 375 and
1440 px, both themes. `npm run verify`.

**S5. Measure and publish.** Preregister in `docs/validation-plan.md` before running: the seven
TZ p.3 queries, the 46 discovery queries (`backend/benchmarks/eval-set-unseen-v4.json`) and the 64
original queries, each in rules mode and in model mode with a fresh cache namespace, sequentially on
one stand. Report both first-result metrics from the G0 manifest, products shown out of four,
dropped-ID count, calls and tokens per search, p50/p95 latency cold and cached, and cost per
1000 searches from token counts. Publish results in `docs/evidence.md`, including losses against
rules mode. Live calls through the local Codex login are authorised for this step.

## Done when

- The seven TZ queries return relevant, existing catalog products in model mode on the stand.
- No shown product comes from outside the candidate list; licence checks hold in every case.
- Model off, provider down and timeout each show the rules result with a notice.
- Ruff, mypy, backend unit and integration tests, frontend verify pass.
- `docs/api.md`, `docs/design-decisions.md`, `docs/evidence.md` updated; one paragraph in docs
  explains how to replace data and switch provider through `.env`.

## Agent prompt

```text
Implement work/plan-for-server.md on branch feat/for-server, steps S0–S5 in order. Read the plan,
backend/AGENTS.md and frontend/AGENTS.md first. The two model adapters already exist behind the
LanguageModel port; extend them and the task runtime, do not write parallel adapters. Provider is
chosen only by LANGUAGE_MODEL in .env, default codex. Keep the current data, seed and buyer
profiles. The model selects only from candidate IDs; every shown item passes the existing licence,
price and availability checks; any provider failure falls back to the rules result with a visible
notice. Tests first for grounding and fallback. Live calls through the local Codex login are
authorised for S5. Do not touch ../needle-g1-a05b4f8, ../needle-blind-review or the blind labels.
Do not merge into feat/smart-search, do not push. At most two subagents, each in its own worktree,
removed right after merging. Commit by repository rules: Conventional Commits, English, lowercase
subject up to 72 characters, subject only. Before stopping, report which checks ran, the S5 table,
and what failed or was skipped.
```
