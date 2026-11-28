# Plan UX: one product per audience

Source: review of the running stand on 28.11.2026 (http://127.0.0.1:8080, frontend container built
from an earlier commit; queries «антивирус для 50 компьютеров», «замена microsoft office»; widths
1440 and 390). Verdict: UI about 6/10, UX about 3/10.

Root cause: every screen serves three audiences at once (shopper, store analyst, jury), so shopper
pages carry metrics, jargon and debug controls, and the analyst page buries its headline numbers.
This plan separates them and rebuilds the search results and analytics around one primary task each.

Scope: frontend only, in its own worktree, on its own port. Backend findings (B1–B4) are listed for
hand-off and are not touched here.

## Findings

### Search (P0 jury path)

| ID | Finding | Evidence |
|---|---|---|
| U1 | No suggestions appeared while typing; results only on Enter. Code exists: `features/catalog-search/search-form.tsx` queries `GET /api/v1/suggest`, which answers | Typed query, 1 s wait, no listbox |
| U2 | Results are a three-column table (Продукт / Позиция каталога / Цена). Two products per 1440×900 screen. Spec label and value share one size and stack vertically. «Требует подтверждения» repeats twice per row | `product-row.tsx`, `results.tsx` |
| U3 | Internal language reaches the shopper: «До четырёх точных совпадений и замен с ценой не хватает: 2», «Самостоятельная лицензия по умолчанию», «Точное совпадение», «Позиция каталога», raw `license_verification` in the trace | Results header, trace drawer |
| U4 | «Сравнить с BM25» leaves the results and lands on the home page with a compare block; context lost. BM25 means nothing to a shopper | `?compare=` route |
| U5 | No shopper-readable statement of how the query was understood. The smart part is invisible unless the trace drawer is opened | Results header |
| U6 | «Варианты, которые нужно уточнить» has the same visual weight as exact matches and holds off-category items | Antivirus query |
| U7 | Trace drawer shows per-stage milliseconds and model cost to every visitor | «Как получена выдача» |

### Shell and home

| ID | Finding |
|---|---|
| S1 | «Меню» mixes shopper and demo controls: Кабинет магазина, Смотреть как (profile), Языковая модель, language, theme |
| S2 | Three catalog entry points: «Каталог» button, «В каталог» link, «Весь каталог» |
| S3 | The only demo of understanding on the home page is a thin strip «Как поиск понимает запрос» with cryptic samples (`rfcgthcrbq`, «сервер») |
| S4 | Home ends after 12 static products with no footer. Utility links (Для юрлиц, Оплата и доставка, Контакты) and category links must be checked; dead ones go |

### Analytics `/staff`

| ID | Finding |
|---|---|
| A1 | First screen is a list of 19 failed queries; the headline numbers (26,4 % failed, 23,6 p.p. below BM25) sit two screens down |
| A2 | «Популярные запросы» card scrolls inside itself and leaves about 500 px of empty card below |
| A3 | 19 identical row buttons «Отправить аналитику» duplicate the bulk «Проверить неудачные запросы» on the Analyst tab; the verb does not say what happens |
| A4 | Analyst proposal cards show input/output tokens, model ID and rubles to four decimals |
| A5 | Metric labels read like a spec: «Меньше четырёх совпадений и замен с ценой», «Четыре доступных товара и более» |

### Mobile

| ID | Finding |
|---|---|
| M1 | At 390 px one result fills the screen; facts stack line by line |

### Backend hand-off, out of scope here

| ID | Finding |
|---|---|
| B1 | Suggest ranking: «антив» returns EgoSecure Antivirus first |
| B2 | «антивирус для 50 компьютеров»: 2 matches, then Kaspersky expert-services certificate and UserGate NGFW (213 000 ₽); Kaspersky and PRO32 antiviruses absent although PRO32 is on the home page |
| B3 | Complement «Облачное хранилище S3 — 3,00 ₽» shows a per-GB-month price as the product price |
| B4 | Failed queries include layout-swapped «фтнвуыл» (anydesk) and «ьфчзфекщд узз» while the home page demos layout correction |

These likely overlap plan-v4 (unseen category queries). The UX agent shows whatever the API returns,
honestly; it does not filter or reorder results on the client to hide them.

## Target model

Three layers, one switch.

1. **Storefront** (default). Search, results, catalog, product variants. Shopper language only.
   One understanding line under the query, built from fields the API already returns, for example
   «Поняли как: антивирус · от 50 устройств · исправили раскладку». No metrics, no BM25, no costs.
2. **Demo layer** (one switch «Как работает поиск», also `?demo=1` for the runbook, remembered per
   browser with guarded storage). Adds on the same pages: trace drawer, inline BM25 comparison,
   language-model toggle, buyer profile selector, technical chips. Turning it off never changes
   results, only what is shown.
3. **Store cabinet** `/staff`. Analytics and analyst, reached from one header link, not from the
   shopper menu body.

## Steps, in order

### H0. Worktree, stand, before shots

- `git worktree add ../needle-ux -b feat/ux-overhaul feat/smart-search`. Never edit the main tree
  `../needle`, never stop or rebuild the stack on 8080/8000/55432, never restart the backend.
- Stand: `cd ../needle-ux/frontend && npm ci && npm run build && npm run preview -- --host 127.0.0.1
  --port 8081 --strictPort`, left running. Vite proxies `/api` to the running backend on
  `127.0.0.1:8000` (`API_URL` default). If the backend is down, stop and report; do not start one.
- Capture before shots from 8081 with Playwright (`@playwright/test` is installed): home, results for
  «антивирус для 50 компьютеров» and «замена microsoft office», catalog, `/staff` overview and
  analyst tab, each at 1440×900 and 390×844, dark and light, RU. Save under
  `work/audits/ux/before/`. Reproduce U1 and record why the listbox did not show.

### H1. Demo layer and shell (S1, S2, U7)

- Add the demo switch as a shared preference, same pattern as the existing model preference.
- Header: logo, «Каталог», search field, «Запрос цены», «Кабинет магазина», menu with language,
  theme and the demo switch only. Model toggle and profile selector render only in demo mode.
- One catalog entry point; remove the duplicates.

### H2. Suggestions (U1)

- Make the existing combobox visibly open while typing (debounced, keyboard and pointer, empty and
  error states, `aria-activedescendant`). Rows: corrected query first if the API reports one, then
  up to 5 products with image, vendor, name, price. Enter on the field still runs full search.
- Ranking quality is B1; do not reorder on the client.

### H3. Results (U2, U3, U5, U6, M1)

- Replace the table with result rows without a column header. Each row: image, vendor, name,
  one reason line in shopper words from API fields (analog of, devices, corrected layout), up to
  three inline fact chips (term, licence type, devices), price, «Открыть в Softline», variants link.
- Facts with unknown values collapse into one muted «условия уточняются» mark instead of repeated
  «Требует подтверждения».
- Header: query, understanding line (U5), count in plain words. When fewer than four matches:
  «Нашли 2 точных совпадения. Похожие варианты ниже.» No KPI phrasing anywhere in the storefront.
- «Нужно уточнить» group collapsed by default with its count, rows in a compact density; it stays
  visible and honest.
- «Дополняет решение» as a horizontal strip of compact cards after the main list.
- Density targets: at least 4 result rows in the first 1440×900 screen, at least 2 at 390×844.
- Full width layout with the existing grid; no narrow centred column with empty side fields.

### H4. Inline comparison and trace (U4, U7, S3)

- In demo mode, «Сравнить с BM25» toggles a split on the same results page: Needle left, BM25
  right at ≥1024 px; tabs on mobile. Reuse the existing comparison data source; no new endpoint.
- Trace drawer: all stage names from dictionaries (no raw keys), demo mode only.
- Home: replace the thin strip with a block of 3–4 clickable example queries, each showing raw
  input → understood query → first result; clicking runs the real search.

### H5. Home end and links (S4)

- Footer with real links only. Check every category and utility link against an existing route or
  catalog filter; remove the dead ones. Catalog on home continues to «Весь каталог».

### H6. Analytics (A1–A5)

- Overview order: KPI strip (failed share with BM25 delta, empty results, four or more available,
  p95 latency; sample size and date muted under each) → before/after table → failed queries as a
  compact table (query, count, reason, status) with row selection and one action «Разобрать
  аналитиком» → popular queries at equal height without inner scroll.
- Plain metric labels (A5) in both dictionaries; keep method and sample visible.
- Analyst cards: telemetry collapses into one muted line «gpt-6.2-sol · 1,31 ₽ · 5,7 с» with the
  full ledger in a disclosure.

### H7. Motion, polish, after shots

- Motion through the existing motion tokens: suggestion open, group expand, split toggle, drawer.
  Apply `animate`, then `review-animations/STANDARDS.md` and `prefers-reduced-motion`.
- `break-ui` on results and analytics (long names, empty, one result, error).
- After shots, same set and paths as H0 under `work/audits/ux/after-1/`.

## Rules

- Frontend rules in `frontend/AGENTS.md` win: tokens from `frontend/DESIGN.md`, 250 lines per file,
  no comments, named exports, RU and EN dictionaries, RU default. Skills: `impeccable`,
  `ui-ux-pro-max` for structure, `frontend-design` for the bar, `emil-design-eng` for polish.
- Keep the Softline-like visual direction, the Needle logo and full-width layouts the user approved.
- Screens consume real API responses; no client-side result filtering; honest error states.
- Each step: tests for the changed behaviour, `npm run verify`, one logical commit per change by
  repository rules. No backend changes, no push, no public deployment.
- At most two subagents at a time (Sol 6.2 or Astra 6.2), each in its own worktree under explicit
  file ownership, removed after merge into `feat/ux-overhaul`.

## Done

- Every U, S, A, M finding closed or listed as open with the reason.
- `npm run verify` passes; Playwright before/after shots exist for the full set.
- Stand on http://127.0.0.1:8081 runs the final build; 8080 stack untouched.
- `work/audits/ux/report-1.md`: per-finding status, shot paths, checks run, density counts, what
  remains. Then stop and wait for review.

## Review loop

The reviewer opens 8081, writes `work/audits/ux/review-N.md` in the `../needle-ux` worktree and
the next round's goal is «address review-N». Each round rebuilds the 8081 preview, adds
`after-N/` shots and `report-N.md`. Merge into `feat/smart-search` only on the user's word.

## Agent prompt

Paste as the goal:

```text
Implement work/plan-ux.md, steps H0 to H7 in order, in a new worktree ../needle-ux on branch
feat/ux-overhaul created from feat/smart-search.

Read first: AGENTS.md, frontend/AGENTS.md, frontend/DESIGN.md, frontend/PRODUCT.md and
work/plan-ux.md. Frontend only. Do not edit the main worktree ../needle, do not stop, rebuild or
restart the Compose stack on ports 8080, 8000 or 55432, and do not change backend code.

Serve your build with vite preview on http://127.0.0.1:8081 against the running backend on
127.0.0.1:8000. Capture Playwright before shots in H0 and after shots in H7 at 1440x900 and
390x844, dark and light, RU, under work/audits/ux/.

For each finding: write a test for the changed behaviour, fix it, run npm run verify, commit by
repository rules. Show only what the API returns; no client-side filtering to hide weak results.
At most two subagents at a time, Sol 6.2 or Astra 6.2, each in its own worktree with explicit
file ownership, removed after merge. No push, no deployment.

When done: leave the 8081 preview running on the final build, write work/audits/ux/report-1.md
with per-finding status, shot paths, checks run and open items, report the URL and the exact
start command, then stop and wait for review.
```
