# Plan v5: UI and UX fixes from the 28.11 stand review

Follows [plan v3](plan-v3.md), [plan-ux](plan-ux.md) and [plan v4](plan-v4.md). Source: a review of
the running Compose stand on 28.11 (`http://127.0.0.1:8080`, model off). Covered: the storefront,
suggestions, results, «Нужно уточнить», the demo layer («Сравнить с BM25», «Как получена выдача»),
the empty state, the catalog view and the three cabinet tabs. Checked at 1440 px in both themes and
at 375 px (light, RU, touch, Playwright), plus direct calls to `POST /api/v1/search`. Mobile
screenshots are in [audits/2026-11-28-ui-review/mobile-375-light/](audits/2026-11-28-ui-review/mobile-375-light/).

Verdict: the storefront looks close to Softline, and the cabinet is the strongest surface. The
search page hides the product's main argument, shows one product above the fold for a core query,
and fails «офис под линукс». The cabinet contradicts itself between tabs. On mobile, two tables
break and the BM25 comparison loses its punch. Scores from the review: storefront UI 6/10, search UX
4/10, cabinet UI 7/10, cabinet UX 5/10.

## Findings this plan closes

### Search behaviour seen in the UI

| # | Finding on the stand | Where it comes from |
|---|---|---|
| S1 | «офис под линукс» → «Понят как office под linux, распознали транслитерацию» → «Товары не найдены» (0 results). «офис для линукса» and «офис linux» return 2 available, «офисный пакет для astra linux» returns 4. Run 6 lists the TZ p.3 query «офис» as failing | `domain/normalization.py::transliterate` and the correction path in `domain/search.py` (kind `transliteration`) rewrite the whole query. «под» survives as a content term in `intent.attributes`. Intent confidence is 0.35 and no category is resolved |
| S2 | The empty state is a dead end: an inbox icon, «Попробуйте название вендора или уберите часть условий», no actions. `docs/design-system.md` promises one-condition relaxation with a computed count | `features/catalog-search/results.tsx`, the empty branch |
| S3 | The first search after a backend restart took 7.4 s under a skeleton (`/api/v1/search` resource timing). Warm searches take 0.5–1.4 s. «Проверка условий лицензии» alone takes 0.4–0.9 s | No warm-up at startup. The licence check stage is visible in the trace |

### Results page

| # | Finding | Where |
|---|---|---|
| R1 | «антивирус для 50 компьютеров»: one exact row is visible. Four more sit collapsed under «Нужно уточнить (4)», below the fold on both widths. The TZ asks for at least four options | `result-groups.tsx`, `result-blocks.tsx` |
| R2 | Clarification rows say «условия уточняются» without saying what. The data is there: «на 1 год и 5 узлов» against a request for 50. Prices are not comparable: 80 818 ₽ for 50 PCs sits next to 15 750 ₽ for 5 nodes | `product-row/row-reason.tsx`, `use-row-facts.ts` |
| R3 | Three product representations on one page: a list row (matches), a tile (complements) and a row again (promotions). The home page adds a grid and a mini card | `product-row/`, `complement-strip.tsx`, home sections |
| R4 | On a desktop row the name sits left and the price and actions right, with about 500 px of empty middle. «Открыть в Softline» repeats in pink on every row. «2 952 варианта», «1 755 вариантов» are noise | `product-row.module.css`, `product-variants.tsx` |
| R5 | Complements for an antivirus include «Облачное хранилище S3 — 3,00 ₽» (a per-unit price shown as a product price) and Paragon VM Backup for ESX. «Акционные предложения» shows UserGate NGFW at 229 000 ₽ for an antivirus query | `complement-strip.tsx`. The promotion block ignores query scope |
| R6 | Header hierarchy is flat: the query title, «Поняли как» chips and the found summary have the same weight. The interpretation chips are the main difference from BM25 and look like tags | `understanding.tsx` |
| R7 | The suggestion shows Kaspersky Standard at 2 749 ₽, the home card at 1 129 ₽. Neither says «от» | suggestion item vs storefront card price source |

### Demo layer

| # | Finding | Where |
|---|---|---|
| D1 | «Сравнить с BM25» and «Как получена выдача» appear only after a switch inside «Меню». The same menu mixes buyer navigation, language, theme, the demo switch, the model switch and a truncated «Смотреть как» profile select | `app/app-header/store-menu-body.tsx`, `features/demo-switch` |
| D2 | The BM25 comparison counts «Needle — 1 продукт» against «BM25 — 4 продукта» (UPS batteries and Honor cases). Needle's column ignores the four clarification rows the page itself shows, so the headline reads as a loss | `features/search-comparison/comparison-split.tsx`, `engine-column.tsx` |

### Mobile, 375 px

| # | Finding | Where |
|---|---|---|
| M1 | Cabinet «Неудачные поиски»: the «Проверен без предложения» chip squeezes the query column to one character. «позитив xspider про» and «Ничего не нашли» render one letter per line, so one row is about 650 px tall ([15-xspider.png](audits/2026-11-28-ui-review/mobile-375-light/15-xspider.png)) | `features/search-analytics/query-list/` |
| M2 | Cabinet «Сравнение на синтетических сессиях»: the table scrolls inside its card and «После: умный поиск» is off screen with no scroll cue ([14-table.png](audits/2026-11-28-ui-review/mobile-375-light/14-table.png)) | `features/search-analytics/synthetic-comparison/` |
| M3 | `/staff#staff-analyst` and `#staff-benchmarks` scroll the header half off screen and draw a square black focus box around the h1 ([12-analyst.png](audits/2026-11-28-ui-review/mobile-375-light/12-analyst.png)). The same square ring sits on the «Меню» button after Escape on desktop | `pages/staff`, focus-on-navigation logic |
| M4 | The BM25 comparison becomes tabs «Needle \| BM25», with Needle's single product open. The contrast needs a tap nobody will make ([08-scrolled.png](audits/2026-11-28-ui-review/mobile-375-light/08-scrolled.png)) | `comparison-split.tsx` |
| M5 | The first product starts about 280 px below the header: title, chips, summary and two stacked 36 px buttons. A row is about 230 px tall (name, description, badge, tags, price, link, variants), so 2.5 products fit per screen | `results.module.css`, `product-row.module.css` |
| M6 | Five suggestions fill the screen. «Лаборатория Касперского» wraps to two lines in each one. A seven-digit price squeezes the name to three lines ([03-typeahead.png](audits/2026-11-28-ui-review/mobile-375-light/03-typeahead.png)) | suggestion list in `search-form.tsx` |
| M7 | No «Каталог» button in the mobile header. The category ribbon shows 2.5 items with no scroll cue | `app-header` |
| M8 | Touch targets below the 44 px rule in `docs/design-system.md`: «Сравнить с BM25» and «Как получена выдача» are 36 px, the variants buttons 36 px, the catalog example chips 36 px, product-name links in grids 18 px tall | measured with `getBoundingClientRect` |
| M9 | 12 px text for vendor, tags, «В наличии», «Варианты от…» and cabinet statuses. 10 px for «Учтено запросов: 72» and «С известной стоимостью» | tokens and module CSS |

### Cabinet

| # | Finding | Where |
|---|---|---|
| A1 | «Обзор» says «4 и больше товаров на выбор 44,4 %» and «Пустая выдача 15,3 %». «Прогоны» says 96,9 % and 0 %. These are different samples (72 synthetic sessions vs the 64-query set), but the page does not say so where the numbers are | `search-activity/`, `evaluation-comparison/` |
| A2 | «Прогоны» opens on run 6 of 26.11 («Правила, BGE-M3 и gpt-6.1-terra», 91,4 %, 53 из 58). The stand runs rules only, and `context/SESSION.md` records later model-off results. «Эталонный товар на первом месте» on «Обзор» repeats run 6 | `frozen-lead/`, the default run selection |
| A3 | «Популярные запросы» and «Неудачные поиски» list «astra linux», «астра линукс», «astra linxu», «astra linux special edition» as separate rows. «фыекф дштгч» and «rfcgthcrbq cvjkk jabc ctrm.hbnb» appear raw, without the decoding the search page already shows | `query-list/`, `failure-clusters/` |
| A4 | «Активность поиска» has no trend over time, only four numbers | `search-activity/` |
| A5 | Most rows say «Не разобран». Nothing tells the reader the next step is the «Аналитик» tab | `query-list/` |
| A6 | Pink underlined links on nearly every cell. The off model switch is grey and reads as disabled | staff styles |

### Shell, language, theme

| # | Finding | Where |
|---|---|---|
| X1 | A browser with an English locale gets the English UI. `readStoredLocale` prefers `browserLocale()` over `DEFAULT_LOCALE = "ru"`. Repository rule: RU by default | `shared/i18n/locale.ts:24` |
| X2 | The English UI mixes in Russian: «Read as антивирус», a «Completes the solution» heading over «Для восстановления данных после заражения.», Russian offer descriptions | complement reason and intent labels bypass dictionaries |
| X3 | The light theme is closer to softline.ru than the dark one, but first-time visitors get whatever the stored or system choice is | `shared/theme` |
| X4 | The empty state uses a grey slab with an inbox icon, unlike anything else in the storefront | `results.tsx` |

## Execution rules

- Branch `feat/smart-search`. The rules of [plan v1](plan-v1.md) «Execution rules» and the area
  `AGENTS.md` files apply unchanged. UI work goes through `impeccable`, `ui-ux-pro-max` and
  `break-ui`, as `frontend/AGENTS.md` requires. Motion changes follow `review-animations/STANDARDS.md`.
- `docs/design-system.md` and the tokens are the contract. Where this plan changes a rule (touch
  targets, minimum text size, comparison layout), update the document in the same step.
- Every visible bug (M1, M2, M3, X1, R7, S1) gets a reproducing test first: a unit test for the
  frontend logic, a browser test in `frontend/` where layout is the bug, a backend unit test for S1.
- Do not touch `chore/blind-review`, sealed labels, `benchmarks/eval-set-v1.json` or earlier runs.
  Any backend change is checked against the existing model-off evaluation scripts on the original
  set, the task set and the v4 discovery set. A loss on any first-result count blocks the step.
- Do not invent numbers or relevance verdicts in the UI. A count shown on screen must come from the
  API response or a published run, labelled with its sample and date.
- UI copy only through the RU/EN dictionaries.
- At most two subagents at a time, Sol 6.2 or Astra 6.2, each in its own worktree with explicit
  path ownership, removed right after merge. Show unmerged work before deleting it and wait. The
  main agent owns `frontend/src/app/`, `shared/i18n/`, tokens and `docs/`.
- Commit by repository rules, one logical change per commit, docs separate from code. No video,
  cost sheet, form texts, public deployment or push.

## Steps, in order

### P0. Capture the before state

Run `BASE_URL=http://127.0.0.1:8080 node work/audits/ux/capture.mjs ../2026-11-28-ui-review/before`
from the repository root (1440 and 390 px, both themes). Add 375 px light captures of the cabinet
tables and the comparison. Commit the captures with the plan. Write the reproducing tests listed
above. They must fail on the current build.

### P1. Visible bugs (M1, M2, M3, X1, R7)

- M1: on narrow screens the failed-search list becomes stacked cards: query, count, reason, status,
  checkbox. No table cell may shrink below its content's minimum width at any width.
- M2: below 768 px the synthetic comparison renders as metric rows with a «50,0 % → 26,4 %» pair
  and the delta. No hidden column.
- M3: anchor navigation keeps the sticky header visible (`scroll-margin-top` from the header height
  token). Programmatic focus on headings uses `:focus-visible`-only styling with the design-system
  radius, or no ring when focus was moved by script.
- X1: the stored choice wins, then `DEFAULT_LOCALE`. The browser language is no longer consulted.
  Update the locale tests.
- R7: suggestions and storefront cards use the same price source and both show «от» when variants
  differ.

### P2. Search phrasing and the empty state (S1, S2, S3)

- S1: «офис под линукс», «офис для линукса», «офис linux», «винда под линукс» and «1с под линукс»
  must keep the Russian content words and resolve the platform constraint, not rewrite the query
  as transliteration. A transliteration correction must not fire when the query already contains
  recognised Cyrillic product or platform words. Treat «под» as a platform preposition like «для».
  The test fixture lists the families the catalog actually contains for each query, picked by hand
  and recorded with a one-line reason. Expected: at least four credible options for «офис под
  линукс» or an honest shortfall with the reason. The jargon dictionary J1–J4 is already merged
  (`bb6ca2f`, [evidence](../docs/evidence.md#как-словарь-повлиял-на-поиск)). Build on it, do not
  rebuild it. If a dictionary entry already covers a word, fix only the correction-path rule.
  Record the decision in `docs/design-decisions.md`.
- S2: the empty state offers actions computed by the API: drop one condition (with the count it
  would give), the closest categories, and three example queries. The search runs the alternatives
  through the same use case. No client-side guesses.
- S3: warm the index, the embedding model and the licence-check data at backend startup, before
  the health check reports healthy. Measure the first search after `docker compose restart backend`
  before and after. Publish both numbers in `docs/evidence.md` with method and date.

### P3. Results page (R1–R6)

- R1: when exact matches are fewer than four, «Нужно уточнить» opens by default, and the first
  screen at 1440 × 900 shows at least four rows.
- R2: every clarification row names the mismatch in one line built from row facts: «Лицензия на 5
  узлов, в запросе 50». When the offer scales linearly and the feed states the unit, add the
  recalculated estimate labelled as an estimate. Otherwise state that the price is for the listed
  quantity.
- R3: one product card component with two densities (row, tile), used by matches, clarifications,
  complements, promotions and the storefront. Remove the duplicated styles.
- R4: on desktop the row uses its width: facts and reason in the middle column, price and one action
  cluster on the right. The external link becomes a secondary icon button with a label for
  assistive tech. Variants show as «N вариантов от X ₽» only when the range matters, otherwise as a
  drawer trigger without a count.
- R5: a complement price shows the variant name or unit behind it. Promotions appear only when they
  share the query's resolved category or scope, otherwise the block is hidden.
- R6: the query title stays primary. «Поняли как» becomes a distinct interpretation line (corrected
  query, constraints) with its own visual role, not generic chips.

### P4. Demo layer (D1, D2)

- D1: the store menu keeps buyer items only (catalog, cabinet, language, theme). The demo and model
  switches move to a separate, clearly labelled demo control in the header, visible in the jury
  build. When the demo layer is on, «Сравнить с BM25» and «Как получена выдача» sit in one row under
  the query title. Keep `?demo=1` (or the existing storage key) as a shareable entry for the
  defense.
- D2: Needle's column counts the same visible items the page shows (exact plus clarification) and
  shows each item's category next to its name, so the mismatch on the BM25 side is visible without
  a verdict the system cannot back.

### P5. Mobile (M4–M9)

- M4: the comparison shows both engines on one screen: two narrow columns (image, short name,
  category) or stacked sections with BM25 first collapsed to its category names. No tabs.
- M5: the results header compresses to the title, one interpretation line, and the two demo
  actions as one row of 44 px icon-and-label buttons. The row puts price, external link and variants
  on one line under the name. Target: three rows on the first 375 × 812 screen.
- M6: suggestions use one line for the vendor (ellipsis), clamp names to two lines, and cap the
  list at 60 % of the viewport with internal scroll.
- M7: restore a «Каталог» entry in the mobile header. Give the category ribbon an edge fade or a
  partial next item as a scroll cue.
- M8 and M9: all interactive targets at least 44 × 44 px (hit area may extend beyond the visual).
  Minimum text 13 px in product UI. Record both rules in `docs/design-system.md` and the tokens.

### P6. Cabinet (A1–A6)

- A1: every KPI block names its sample next to the number: «72 синтетические сессии, 7 дней» or
  «Контрольный набор, 64 запроса, прогон N». The two samples sit under separate headings. Never
  side by side without labels.
- A2: «Прогоны» opens on the most recent published run, and its mode (rules, model) is shown in the
  heading. If the latest run matching the stand's mode differs from the best run, show the latest
  by default and keep the others in the selector. «Эталонный товар на первом месте» on «Обзор» uses
  the same default run. Read the published runs from `docs/evidence.md`. Do not compute new ones
  here.
- A3: group popular and failed queries by the normalised intent the search already produces. Show
  the decoded form next to raw layout errors: «фыекф дштгч → astra linux». Each group expands to
  its raw variants with counts.
- A4: add a daily trend for searches and failed searches over the selected period, from the same
  synthetic sessions. If the endpoint does not return per-day counts, add them to the analytics use
  case and `docs/api.md`. Use the `dataviz` and `storytelling-with-data` rules.
- A5: the failed-search block says what happens next and links «Разобрать аналитиком» to the
  «Аналитик» tab with the selection carried over.
- A6: links in tables use the text colour with an underline on hover. The model switch shows a
  normal off state with the «На стенде работают правила» caption, not a disabled look.

### P7. Shell and theme (X2, X3, X4)

- X2: complement reasons, interpretation labels and constraint chips go through dictionaries.
  Catalog data (offer names, descriptions) stays in its source language and is marked `lang="ru"`.
- X3: with no stored choice, the first visit opens in the light theme. The switch still works and is
  remembered. Approved by the owner with this plan.
- X4: the empty state uses the storefront's surface and type styles. No inbox illustration.

### P8. Verify and document

- Re-run the P0 captures with the argument `../2026-11-28-ui-review/after` and compare them side by side in
  `work/audits/2026-11-28-ui-review/README.md`: each finding ID with before and after paths and a
  status (fixed, partly fixed, open with reason).
- `break-ui` on the results page, the comparison and both cabinet tables at 375 and 1440 px.
- `cd frontend && npm run verify`. Backend: `uv run ruff check . && uv run mypy . && uv run pytest
  tests/unit`, plus `tests/integration` if storage or startup changed. Model-off evaluation on the
  original, task and v4 discovery sets, compared with the latest published results.
- Update `docs/design-system.md`, `docs/design-decisions.md`, `docs/for-jury.md` (demo route uses
  the visible demo control), `docs/evidence.md` (S3 timing, any run) and `docs/limitations.md`.

## Done

- M1, M2, M3, X1 and R7 reproduce in tests on the old build and pass on the new one.
- «офис под линукс» returns credible options or an honest shortfall with actions. No first-result
  loss on the original, task or v4 discovery sets, model off.
- «антивирус для 50 компьютеров» shows at least four rows on the first 1440 × 900 screen. Every
  clarification row names its mismatch.
- The BM25 comparison shows both engines on one screen at 375 and 1440 px. The demo actions are
  reachable without opening the store menu.
- Cabinet: no unlabelled number, the default run matches the latest published run, queries are
  grouped by intent, a daily trend is visible, both mobile tables read correctly.
- No touch target under 44 px and no product text under 13 px at 375 px (script check from P0).
- RU by default regardless of browser language, light theme on first visit, no Russian in English UI
  outside catalog data.
- Before and after captures with the finding table, checks run, Compose stand healthy.

## Agent prompt

Paste as the goal:

```text
Implement work/plan-v5.md on branch feat/smart-search, steps P0 to P8 in order.

Read first: AGENTS.md, frontend/AGENTS.md, backend/AGENTS.md and its topic docs, work/plan-v1.md
(execution rules), work/plan-v5.md, docs/design-system.md, docs/evidence.md, and the screenshots in
work/audits/2026-11-28-ui-review/mobile-375-light/.

P0 comes before any code change: capture the before state and write the reproducing tests for M1,
M2, M3, X1, R7 and S1. They must fail on the current build. Then fix each finding in the layer the
plan names. UI work goes through impeccable, ui-ux-pro-max and break-ui. Keep docs/design-system.md
in step with every rule you change.

Never show a number or relevance verdict the API or a published run does not back. Do not touch
chore/blind-review, sealed labels, eval-set-v1 or earlier runs. Any backend change is checked with
the model-off evaluation on the original, task and v4 discovery sets. A first-result loss blocks the
step until fixed or reported.

At most two subagents at once, Sol 6.2 or Astra 6.2, each in its own worktree with explicit path
ownership, removed after merge. Show unmerged work before deleting it and wait. Commit by repository
rules, one logical change per commit, docs separate from code. No video, cost sheet, form texts,
public deployment or push.

When done: after captures and the finding table in work/audits/2026-11-28-ui-review/README.md,
frontend and backend checks run, Compose stand left running. Report the URL, the exact start
command, which Done checks passed, and every finding still open with the reason.
```
