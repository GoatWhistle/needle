# Plan v3: fixes from the jury-style review

Follows [plan v1](plan-v1.md) E5. Source: a review of the running stand on 26.11 at 1440 and 390 px,
the buyer storefront, search, suggestions, variants, trace, analytics overview, analyst and runs,
plus about ten queries sent to `POST /api/v1/search` with the model on and off. Scored against the
six equal criteria in [requirements](../brief/requirements.md): about 9–10 of 18, on the prize
threshold. The core (rules first, model behind ports, frozen set, two baselines) stays. This plan
fixes what a juror hits in the first minute.

## Findings this plan closes

| # | Finding on the stand | Where it comes from |
|---|---|---|
| S1 | Suggestions for «касп» return power distribution units and legal services; «автокад» suggests «АвтоКаталог» while search finds AutoCAD | `repository/index/suggest.py` indexes family and category names and normalised terms only; Cyrillic prefixes of Latin brands and vendor names are not indexed; near-prefix fuzzing fills the rest with noise |
| S2 | «астра линукс воронеж»: the first card shows a 47 400 ₽ support certificate; the exact Voronezh licence at 35 000 ₽ sits last, in «Акционные». РЕД ОС shows a 320 250 ₽ unlimited-VM support offer to an SMB buyer | `domain/catalog.py::representative` ranks available → sale → attribute matches → lowest id; it knows nothing about licence vs support, price or segment |
| S3 | «rfcgthcrbq» is decoded to Kaspersky but the page headline says «rfcgthcrbq»; the buyer never sees the correction | `intent.normalized` is in the response; the UI does not show it |
| S4 | «автокад» returns one unavailable AutoCAD card and no replacement, though nanoCAD 26 and КОМПАС-3D V25 are in the catalog; with the model off the result is empty | no alias for «автокад»; `domain/substitution.py::same_task` has no CAD rule, and CAD families sit in different categories |
| S5 | «замена microsoft office» returns Microsoft Office labelled «Замена»; Р7-Офис is in the catalog | no replacement-intent words; `replacement_scope` turns the named family into the primary and marks it `substitute`; `_OFFICE_SUITE` lists only Microsoft, LibreOffice, OnlyOffice |
| S6 | «касперский для бизнеса» → only Password Manager, shortfall 2; «ноутбук для бухгалтера» → a gaming laptop; «1с бухгалтерия» → empty though 1С families exist; «сервер» → four DEPO Storm, one vendor, 1.1–4 M ₽ | vendor + segment words are not mapped to product lines; no vendor diversity; empty result has no "nearest available" fallback |
| U1 | Result cards are ~360 px tall in two columns; four results take two screens, on a phone the first product starts after 1.5 screens | `features/catalog-search/product-row.tsx`, `results.tsx` |
| U2 | «Соответствует запросу» and «Замена» are the same pink text; «Предложение из каталога» says nothing; offer text is cut mid-phrase; «Воронеж и Linux» reads as broken text; «Открыть в Softline» is a link while «Варианты» is a button; «Варианты (1)» shown | same files |
| U3 | Variants open inline: 803 rows with identical cut names, prices unsorted (12 600, 25 200, 37 800, 4 200), a button per row | `features/catalog-search/family-variants/` |
| U4 | Every page repeats the 250 px maroon hero; results start at y≈400; «Семейств в наличии» is jargon; trace opens inline above results | `pages/search/search-page.tsx`, `search-trace.tsx` |
| U5 | The buyer header shows the staff model switch; the footer links «Дизайн-система»; the storefront has one example query and no category entry points; programmatic focus draws a white ring around the staff hero | `app/app-header/`, footer, `features/catalog-browse/catalog-landing.tsx` |
| A1 | Analytics overview: the largest card is «Число поисков 72»; «55,6 % меньше четырёх» on synthetic sessions contradicts «92,2 % четыре и более» on runs; the best number (91 % vs store 75 % vs BM25 41 %) is on the third tab; bars are one colour; no deltas; no cost | `features/search-analytics/` |
| A2 | Analyst cards show only a result: no steps, the change itself is not the headline, before/after are pink sentences, three cards show the same «51 → 52 из 58» without saying each was checked alone, tokens are not in rubles | `features/search-analytics/proposal-queue/`, `usecase/analysis.py` |

## Execution rules

- Branch `feat/smart-search`. Rules of [plan v1](plan-v1.md) «Execution rules» apply unchanged:
  Clean Architecture layers, pure domain functions, checks after each step, numbers only in
  `docs/evidence.md` with method, sample and date, bad results published.
- Live model calls through the local Codex login are authorised for runs and for the analyst.
- Do not change `benchmarks/eval-set-v1.json` or earlier runs. New sets and runs sit next to them.
- Every fix lands with a unit test that reproduces the finding first.
- UI copy goes through the RU/EN dictionaries; check 375 and 1440 px, both themes, both languages.
- At most two subagents at a time, each in its own worktree, removed right after merge. The main
  agent owns `main.py`, `settings.py`, `usecase/interface/`, migrations and `docs/api.md`.
- Submission materials (video, cost sheet, form texts, public stand, push) stay out of scope.

## Steps, in order

### F0. Freeze the task-phrasing set before any fix

`eval-set-v1` has vendor and product names only, so S4–S6 are invisible to it. Write
`benchmarks/eval-set-tasks-v1.json` in the same format: 24–30 queries in four strata, each with
acceptable families picked by hand from the catalog and a one-line reason.

- **replacement**: «автокад», «замена autocad», «аналог microsoft office», «замена microsoft
  office», «чем заменить фотошоп», «российский аналог anydesk»;
- **task**: «антивирус для офиса на 10 компьютеров», «защита рабочих станций», «резервное
  копирование серверов», «видеоконференции для компании», «удалённый доступ к компьютеру»,
  «сканер уязвимостей», «электронная подпись»;
- **vendor + segment**: «касперский для бизнеса», «microsoft для дома», «1с бухгалтерия»,
  «астра для сервера»;
- **hardware by purpose**: «ноутбук для бухгалтера», «сервер для 1с», «сервер для малого офиса».

Record the method in `docs/validation-plan.md` before running. Then **run 5**: the current build
on this set, rules and live model, published as is. This is the "before" for F2–F5.

### F1. Suggestions (S1)

- Index vendor names (RU and EN) as targets that expand to the vendor's available families.
- Index surface forms of lexicon terms and `_ALIASES` keys, not only normalised forms, so «касп»
  prefixes «касперский» → Kaspersky.
- Add a transliteration form for Cyrillic prefixes of three or more letters, and the keyboard
  layout form, as extra prefix queries.
- Near-prefix fuzzing only when exact prefixes give fewer than `limit / 2`, and never return a
  family whose name, vendor or aliases do not share the first two letters with some query form.
- Suggestions and search agree: when the full query resolves to a family, that family is first.
- UI: prices never wrap (`white-space: nowrap`, tabular numbers); vendor line under the name; the
  dropdown overlays content and does not resize the hero.
- Tests: «касп», «каспер», «астр», «крипт», «автока», «rfcg», «энид» each put the expected vendor in
  the top three; no unrelated category in the top five.

### F2. Offer choice (S2)

New pure function in `domain/` that classifies an offer by name and attributes: `licence`,
`renewal`, `support`, `service`, `hardware`. `representative` ranks: available → attribute matches
(query words such as «Воронеж») → kind (licence before renewal before support/service) →
segment price preference (SMB: the cheapest offer of that kind; enterprise and public sector: no
price preference) → sale → id. `BuyerContext.choose` keeps its preference on top of this.

- The promotion block never repeats a family already shown above; if the promoted offer is a better
  match for the query than the shown one, the card shows the promoted offer instead.
- Product cards show «от X ₽» when the family has cheaper available offers than the shown one.
- Tests: the Voronezh licence wins over the support certificate for «астра линукс воронеж»; РЕД ОС
  for an SMB buyer shows a licence, not unlimited-VM support.

### F3. Show the correction (S3)

- The search response carries `corrected_query` when `intent.normalized` differs from the typed
  query by layout, transliteration or spelling, with `kind` of correction.
- The results header shows «Показаны результаты по запросу «касперский» · Исправлена раскладка ·
  Искать «rfcgthcrbq»». The last link reruns the literal query with correction off.
- Add a `literal` flag to `SearchInput`; the trace records it.

### F4. Replacements and task queries (S4, S5)

- Aliases: «автокад» → autocad, «автодеск» → autodesk, «фотошоп» → photoshop, «ворд» → word,
  «эксель» → excel, «аутлук» → outlook, «вмвар» → vmware, «зум» → zoom, «тимс» → teams.
- Transliteration fallback in `interpret_words`: an unknown Cyrillic word is transliterated and
  spell-corrected against Latin lexicon words before it is dropped.
- Replacement intent: «замена», «заменить», «аналог», «альтернатива», «вместо», «импортозамещение»,
  «российский», «отечественный». The named family becomes the source, is excluded from the top
  four (it may stay below as «Вы искали»), and same-task families from other vendors fill it.
- `same_task` rules: CAD (AutoCAD, nanoCAD, КОМПАС, BricsCAD, ZWCAD), office suites (add Р7-Офис,
  МойОфис), remote access (AnyDesk, Ассистент, RuDesktop, TeamViewer), video meetings (МТС Линк,
  TrueConf, Контур.Толк, Zoom), image editing (existing). Each rule may cross categories, like the
  network scanner rule.
- R4 as written: an unavailable sought family stays first and does not count; replacements fill
  four available places. The shortfall line becomes «AutoCAD сейчас нет в наличии. Ближайшие
  замены: …» instead of «не хватает: 4».

### F5. Vendor + segment and diversity (S6)

- «для бизнеса», «для организаций», «корпоративный» map to the vendor's business categories;
  «для дома» to home categories. Kaspersky for business returns Small Office Security, Endpoint
  Security and Total Security for business before Password Manager.
- Hardware purpose words («для бухгалтера», «офисный», «для 1с») exclude gaming lines and prefer
  business series; record the word list in `docs/design-decisions.md`.
- Diversity: in a group of four, at most two families from one vendor unless the query names the
  vendor. «сервер» shows at least three vendors and sorts by price within the SMB segment.
- An empty result for a resolved vendor («1с бухгалтерия») falls back to that vendor's available
  families with the line «Точного совпадения нет, вот что есть у 1С».

### F6. Results UI (U1, U2, U4)

- Search page: a compact sticky search bar (query, profile, button) instead of the hero; results
  start in the first screen at 1440 × 800 and within the first 1.2 screens at 390 px.
- Result card: image 120 px, vendor, name, one verdict badge, price («от X ₽»), availability, one
  primary button «Открыть в Softline», secondary «N вариантов» only when N > 1. Four cards in one
  row at 1440 px, one column at 390 px with the image on the left.
- Badges: «Точное совпадение» (positive token), «Аналог» (neutral), «Нет в наличии» (muted). No
  two verdicts share a colour.
- Offer text: key facts as up to three chips (edition, term, licence or support) parsed from
  attributes; the full name in a tooltip; no cut mid-word.
- Matched words show as highlighted chips «совпало: Воронеж», or not at all.
- Header line: «Найдено 4 продукта · 1 точное совпадение, 3 аналога». No «семейств».
- Trace moves to a side drawer. When no model step ran it says «Правила уверены, модель не
  понадобилась — 0 ₽» and shows the total time.

### F7. Variants drawer (U3)

- A side sheet (bottom sheet at 390 px) instead of inline expansion.
- Facets from attributes (edition, protection level, term, licence or support, delivery) with
  counts; sort by price ascending by default; the part of the name that differs between variants is
  emphasised and the common prefix is shown once at the top.
- Paged at 20 with «Показать ещё»; characteristics expand inside the row, not as a separate button.

### F8. Storefront and shell (U5)

- The model switch leaves the buyer header. It lives in the staff area and in a small «Демо» menu
  in the header together with the buyer profile («Смотреть как: …»).
- Remove «Дизайн-система» from the product footer and navigation; the page stays reachable by URL.
- Landing: category chips (ОС, антивирусы, офис, резервное копирование, серверы, ноутбуки) that
  run a category search; five example queries including «rfcgthcrbq», «сервер», «автокад»,
  «замена microsoft office».
- Programmatic focus after hash navigation uses `:focus-visible` only; no ring on the hero.

### F9. Analytics overview (A1)

- Lead row: «Эталон на первом месте: 91 % против 75 % у поиска магазина и 41 % у BM25» from the
  latest run, with sample size and date, linking to Runs.
- KPI cards: failed searches with the change against BM25, empty results, four-or-more, p50/p95
  latency, model share of searches and cost per 1000 searches in rubles. The search count becomes a
  caption, not a card.
- Explain the two samples side by side: frozen set (64 queries, what we measure) vs synthetic
  sessions (traffic model with deliberately absent products). Absent-product queries are labelled
  «нет в каталоге — спрос» and counted separately, so the synthetic «меньше четырёх» is not read as
  the quality number.
- Failed searches grouped into clusters with counts and an action «Отправить аналитику».
- Colour encodes direction: better, worse, unchanged. Tables do not trap the scroll.

### F10. Analyst as a visible agent (A2)

- Each proposal shows its steps from stored evidence: observed cluster (queries, counts, follow-up
  clicks) → diagnosis (model or rules, tokens, time, cost in rubles) → candidate change → check on
  64 frozen queries → regressions → verdict.
- Headline is the change itself: «astra linxu → Astra Linux Special Edition».
- Before/after as a small table with signed deltas and colour; a line says each proposal was checked
  alone against the same baseline.
- Preview: the results for the cluster's top query before and after, side by side.
- Agent loop for clusters without a follow-up click: the analyst proposes up to three candidate
  families through the search tool, checks each on the frozen set, keeps the best non-regressing
  one, and records every attempt, including rejected ones.
- Cost: tokens converted with a dated public price per million tokens, recorded in
  `docs/evidence.md`.

### F11. Runs and docs

- **Run 6**: `eval-set-v1` and `eval-set-tasks-v1`, rules and live model, same build. Compare with
  runs 4 and 5 query by query. A regression on `eval-set-v1` blocks the merge of the step that caused
  it.
- Update `docs/evidence.md`, `docs/limitations.md`, `docs/for-jury.md`, `docs/api.md`,
  `docs/design-decisions.md` and the demo scenario in plan v1.

## Done

- The seven suggestion prefixes in F1 pass; «касп» shows Kaspersky first.
- «астра линукс воронеж» shows the Voronezh licence on the first card; «rfcgthcrbq» shows the
  correction; «автокад» shows AutoCAD unavailable first and four available CAD replacements;
  «замена microsoft office» shows no Microsoft product in the top four.
- Run 5 and run 6 are published; `eval-set-v1` first-place and four-available do not drop below
  run 4.
- Search, variants, analytics and analyst pass the F6–F10 checks at 375 and 1440 px, both themes,
  both languages; frontend and backend checks pass; the Compose stand is left running.

## Agent prompt

Paste as the goal:

```text
Implement work/plan-v3.md on branch feat/smart-search, steps F0 to F11 in order.

Read first: AGENTS.md, backend/AGENTS.md and its topic docs, frontend/AGENTS.md, work/plan-v1.md
(execution rules and E5), work/plan-v3.md, work/domain-model.md, docs/validation-plan.md.

F0 comes before any code change: freeze benchmarks/eval-set-tasks-v1.json, record its method in
docs/validation-plan.md, run run 5 with rules and with the live model, publish it as is.

For every finding in the plan's table: reproduce it in a unit test, fix it in the layer the plan
names, keep domain rules pure, then run backend checks (ruff, mypy, unit, integration when storage
changes) and frontend verify. Do not edit eval-set-v1 or earlier runs. A regression on eval-set-v1
first place or four-available blocks the step until fixed or reported.

Live model calls through my local Codex login are authorised. At most two subagents at a time,
each in its own worktree, removed after merge. Commit by repository rules, one logical change per
commit, docs separate from code. No video, cost sheet, form texts, public deployment or push.

When done: run 6 published next to runs 4 and 5, docs updated, Compose stand running. Report the
URL, the start command, which Done checks passed, and anything left open.
```
