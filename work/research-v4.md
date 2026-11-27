# Research brief v4: unseen queries and the recommendation graph

A thinking task, not an implementation task. The agent investigates two weak areas of the search,
measures them on the running stand, decides how to fix them, and writes two documents: a research
memo with the evidence and the reasoning, and `work/plan-v4.md`, a complete implementation plan
with a goal prompt for a future agent who will do the work. This agent changes no product code.

## Why these two

- The customer requires at least four products and recommendations per query, plus analytics of
  failed queries ([requirements](../brief/requirements.md)).
- At kickoff the organizers said the check uses similar phrasings for the same vendors
  ([briefing 07:31–07:51](../brief/sources/briefing-transcript.txt)). So the jury will type queries
  we never saw. That is where we fail today.
- For upsell, logical links are enough; internal sales funnels will not be provided
  ([briefing 10:43–12:28](../brief/sources/briefing-transcript.txt)).

## What is known (verify, do not trust)

### Topic 1. Unseen queries

- The model gate is rule confidence, not result quality. `usecase/online_search.py:121` skips the
  model when `intent.confidence >= 0.85`. `domain/intent.py:171` assigns 0.98 for a family or lexicon
  term, 0.85 for a category or vendor, 0.35 otherwise. A query that matched only a category or a
  vendor therefore never reaches the model, even when the results are empty or wrong.
- Observed failures on the stand (27–28 Nov, by hand, not a fixed sample): «антивирус»,
  «бухгалтерия», «впн для удаленки», «почта для бизнеса» corrected to «почва», «офисный пакет»
  without МойОфис or Р7, «1с», «zoom», «dr web».
- Typo correction (`domain/intent.py` `interpret_words`, rapidfuzz) can replace a real Russian word
  with a catalog word. pymorphy3 is already a dependency and can tell known words.
- Retrieval: bm25s top 60 plus BGE-M3 / FAISS top 60, fused by reciprocal rank
  (`usecase/search.py` `_retrieve`, `domain/retrieval.py`). Why dense retrieval does not rescue
  «почта для бизнеса» is not known.
- Synonyms: 15,044 rows (13,356 from the catalog, 1,688 from an offline model pass).
- Sol 6.2 through the Codex SDK: p95 11.11 s on the SKU benchmark, so any online model call is a
  latency cost the design must justify.

### Topic 2. Recommendations and the graph

- Table `relation` (`backend/migrations/postgres/20261126112416_catalog_search.sql:75`):
  `from_family_id`, `to_family_id`, `kind` in compatible / complements / richer_edition / analog,
  `source_url NOT NULL`, `source_quote`. It has 0 rows and no code reads it.
- Table `upsell_rule` (category to needed category, origin briefing / team / model): 10 rows.
- Complements today come from `domain/upsell.py` (`complementary`, `coverage`); substitutes from
  `domain/substitution.py` and `domain/replacement_scope.py` (hand-written task rules such as photo
  editing, network scanners).
- SKU licence verification (`domain/license_constraints.py`, `usecase/license_selection.py`) can
  leave one verified product and push the rest into an «unverified» block. Example: «антивирус для
  офиса на 10 компьютеров» shows one verified product and four unverified. This conflicts with the
  four-product requirement.
- The renewal-only MaxPatrol SKU is demoted, which cost five legacy cases (72→66/82). The proposal
  on the table is a label instead of demotion.

## Decisions already taken (2026-11-28, do not reopen)

- **Goal.** The product must win all six equal jury criteria, not only search quality. This brief
  is the search and recommendations track; other criteria get their own briefs.
- **Both kinds of unseen query.** Vendor-anchored paraphrases around the ten customer queries (what
  the brief says the jury will type) and vendorless category or task phrasing (what a real buyer
  types). Measure and report the two strata separately.
- **Full recommendation graph, three edge tiers, labelled by origin:**
  - *vendor*: a vendor or registry URL and quote; shown to the buyer as backed by the vendor;
  - *catalog*: derived by rules from the feed (category, task, vendor, edition);
  - *model*: proposed offline by a model, passed rule validation and a hand-checked sample.

  Today `source_url` is `NOT NULL`. The plan must change the schema so the tier is stored
  (for example an `origin` column) and `source_url` is required only for the vendor tier. The buyer
  sees what each recommendation rests on.
- **Model on hard queries is allowed, progressively.** Rules answer immediately; when the quality
  gate fires, the model result replaces it with a visible label. The plan reports the share of
  queries that reach the model and the latency they see. The brief says speed matters less for the
  prototype.
- **The quality gate is a multi-step agent.** Detect a bad result set, rewrite the query, retrieve
  again, check category and licence fit, give a verdict. Each step is written to the search trace
  and is visible in the staff area. This serves the «агентность» criterion as well as search.
- **Workflow.** This agent researches and writes the plan; the orchestrator reviews the plan; a
  separate agent implements it.

## Questions the memo must answer

### Topic 1

1. **Failure taxonomy.** Probe the stand with unseen queries you write yourself (see Method): at
   least 25 vendor-anchored paraphrases around the ten customer queries and at least 20 vendorless
   category or task queries, reported separately. Classify each failure by the first stage that went wrong: normalization or correction,
   intent (family / category / vendor / purpose), retrieval (relevant family not in top 60 of
   either index), fusion or ranking, assembly or display filters. Give counts per stage.
2. **Gate on result quality.** Which observable signals predict a bad result set: empty, fewer than
   four exact or substitute, category mismatch between intent and results, small score margin,
   correction of a known word, other? For each, how often it fires on good queries (false alarms)
   versus bad ones, measured on your probe set. Propose the gate rule and what the model does when
   it fires: rewrite the query and retrieve again, pick a category, or judge candidates.
3. **Category intent.** How should «антивирус», «офисный пакет», «бухгалтерия», «впн», «почта для
   бизнеса» resolve? Options to compare: a hypernym lexicon built offline by a model and validated
   against feed categories; feed category names and paths alone; dense retrieval over category
   descriptions; something else. What does the result list look like for a category query (ranking
   inside the category, popularity, import substitution first)?
4. **Correction guard.** Rule for when a known word may be corrected. Check it against the layout,
   transliteration and typo cases that already work (`backend/benchmarks/eval-set-v1.json`), so the
   guard does not break them.
5. **Dense retrieval.** Explain with evidence why BGE-M3 does or does not surface the right
   families for the failed queries: not in the dense top 60, lost in fusion, or removed later.
6. **Agent loop and latency.** Design the gate as the multi-step agent above: its tools (existing
   use cases and domain functions it may call), the order of steps, stop conditions, the trace
   record per step, and the fallback when the model is off or times out. For the probe set, how
   many queries would reach the model and what latency they see under progressive delivery.

### Topic 2

7. **What the graph is for.** Which user-visible blocks would read `relation`: alternatives to fill
   up to four, «дополнит решение», richer edition, import substitution. Which of today's hand rules
   it replaces and which it keeps.
8. **How to fill each tier.** For vendor, catalog and model tiers: concrete sources (vendor
   compatibility pages, the Russian software registry, a curated import substitution map such as
   MS Office → МойОфис / Р7 and Windows → Astra Linux / РЕД ОС, feed categories and attributes, an
   offline model pass with rule validation), the schema change, how each tier is labelled to the
   buyer. Estimate coverage per kind and tier on the real feed, and the error rate on a
   hand-checked sample of at least 30 proposed edges per non-vendor tier.
9. **Four products versus verification.** Propose how to keep four products visible when SKU
   verification leaves fewer: verified first, then nearest unverified with a label, then graph
   analogs. Decide MaxPatrol: label or demote.
10. **Graph search.** Is a one-hop lookup enough, or does anything need traversal (for example
    analog of a complement)? Prefer the simplest thing that meets the requirement.

## Method

- Read first: `context/` (three files), `backend/AGENTS.md` and its topic documents,
  `work/solution.md`, `work/domain-model.md`, `docs/design-decisions.md`, `docs/evidence.md`,
  `work/design/search-eval/query-language.md` (Saveliy's prototype parsing notes, a source of
  ideas, not of truth).
- The stand runs at `http://127.0.0.1:8080`. Use the API read-only: `POST /api/v1/search`,
  `GET /api/v1/search/{search_id}/trace`, `GET /api/v1/suggest`, `GET /api/v1/catalog`. Read the
  controllers for request shapes. Keep the model off for the baseline; live calls through the local
  Codex login are authorised for a small probe of the gate idea, and each one is logged in the memo.
- Probe set: write the unseen queries before running any of them and save them in the memo. Cover
  the vendors and categories in the feed, mix category words, task phrasing («для удаленки», «для
  бухгалтера»), brand misspellings, short forms, English names. Do not reuse queries from
  `eval-set-v1.json`, `eval-set-tasks-v1.json` or Saveliy's holdout; those stay clean for later
  evaluation.
- Every claim in the memo carries its evidence: the query, the trace stage, a `file:line`, or a
  count with its sample size and date. Separate measured from assumed.
- At most two subagents at a time, on Sol 6.2 or Astra 6.2.

## Constraints on proposals

- Clean Architecture: rules in `domain`, orchestration in `usecase`, the model only behind the
  `LanguageModel` port with a deterministic fallback. The main scenario must work with the model off.
- No proposal may be tuned on the evaluation sets.
- The four-product requirement and honest labels win over a cleaner-looking list.
- Prefer one general mechanism over a list of special cases per query.

## Deliverables

### 1. Research memo: `work/research/search-v4.md`

English. Sections:

1. Summary: the changes recommended, in order, one line each with expected effect.
2. Probe set and baseline results (table: query, expected, got, failing stage).
3. Topic 1: answers to questions 1–6, each with options, trade-offs, the choice and why.
4. Topic 2: answers to questions 7–10, same format, plus the edge sample and its error rate.
5. Risks and open questions.

### 2. Implementation plan: `work/plan-v4.md`

The plan a future agent executes without this conversation and without re-doing the research.
Same shape as [plan v3](plan-v3.md):

- **Title and goal**: what changes for the buyer and the jury, in two or three lines.
- **Findings this plan closes**: numbered, each pointing to its section in the memo.
- **Execution rules**: branch `feat/smart-search`; rules of [plan v1](plan-v1.md) «Execution rules»
  apply; Clean Architecture layers; model behind the `LanguageModel` port with a deterministic
  fallback; every fix lands with a unit test that reproduces the finding first; numbers only in
  `docs/evidence.md` with method, sample and date, bad results published; earlier eval sets and runs
  never changed; at most two subagents at a time on Sol 6.2 or Astra 6.2, each in its own worktree,
  removed right after merge; the main agent owns `main.py`, `settings.py`, `usecase/interface/`,
  migrations and `docs/api.md`; no video, cost sheet, form texts, public deployment or push.
- **Steps, in order** (G0, G1, ...). G0 freezes the evaluation set and the method in
  `docs/validation-plan.md` and runs the "before" measurement; the last step reruns it as "after"
  and updates docs. Each step states:
  - the problem, with a link to the memo;
  - the exact change: modules and functions to add or modify (`file:function`), new domain types and
    their fields, port changes, migration and seed changes, API and frontend changes if any;
  - the rule or algorithm in prose precise enough to implement (thresholds, order of checks,
    fallback when the model is off or times out);
  - tests to write first (unit cases with input and expected output, integration if storage changes);
  - how to verify on the stand (queries and what must appear);
  - done criteria with numbers where they exist.
- **Graph filling**: where each `relation` kind comes from, the source file format in the repo, the
  import path through existing use cases, the manual review step, and the expected edge counts.
- **Measurement**: sets (the frozen unseen set, `eval-set-v1`, `eval-set-tasks-v1`, the SKU
  contract), metrics, thresholds, and which regressions block the merge.
- **Done**: the checklist for the whole plan, including frontend `npm run verify` and backend
  ruff, mypy, unit and integration tests.
- **Agent prompt**: a ready goal prompt in a fenced block at the end, in the style of plan v3.

Add rows for both files to `work/README.md`. Commit only these documents, one `docs` commit by
repository rules. Do not touch `backend/`, `frontend/`, migrations, seeds or benchmark sets.

## Agent prompt

```text
Read work/research-v4.md and do what it describes. This is a thinking and planning task, not an
implementation task. Investigate how Needle handles unseen queries and how a recommendation graph
should work, measure on the running stand at http://127.0.0.1:8080 through the read-only API,
decide how to fix both, and write two documents:
1. work/research/search-v4.md: the research memo with evidence and reasoning.
2. work/plan-v4.md: the full implementation plan in the shape of work/plan-v3.md, with a goal
   prompt at the end for a future agent who will implement it without this conversation.

Rules:
- Do not change product code, migrations, seeds or benchmark sets. Only the two documents and their
  work/README.md rows.
- Write your probe queries before running them; never reuse queries from the evaluation sets.
- Every claim has evidence: query and trace, file:line, or a count with sample size and date.
- Every plan step names the files and functions to change, the rule in prose, tests to write first,
  stand checks and done criteria. The implementing agent must not need to redo the research.
- Baseline with the model off. Live calls through my local Codex login are authorised for a small
  probe of the quality gate; log each call in the memo.
- At most two subagents at a time, on Sol 6.2 or Astra 6.2.
- One docs commit by repository rules (Conventional Commits, English, lowercase subject, subject only).

Finish in chat with: the measured baseline, the plan steps in order, and the goal prompt from
work/plan-v4.md.
```
