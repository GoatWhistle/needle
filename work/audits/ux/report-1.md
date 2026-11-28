# UX overhaul, round 1

Date: 28.11.2026. Branch `feat/ux-overhaul` in `../needle-ux`, 11 commits on top of `79092e2`.
Frontend, README, two design documents and the plan changed. Backend code is untouched. No push.

Stand: http://127.0.0.1:8081

```bash
cd ../needle-ux/frontend && npm ci && npm run build && npm run preview -- --host 127.0.0.1 --port 8081 --strictPort
```

## Stand

The main stack failed during the round when the disk filled up and Docker stopped answering. After
space was freed, Docker Desktop was started and `needle-postgres-1` started by hand; nothing was
rebuilt. The phone home page had two columns instead of one; fixed in the last commit.

## Findings

| ID | Status | Note |
|---|---|---|
| U1 | closed | Cause: `/suggest` returns `[]` for long phrases and the list stayed hidden. The panel now shows loading, empty and error states; rows carry image, vendor, name, price. The API reports no corrected query, so no correction row |
| U2 | closed | Rows without column header, up to three fact chips, one muted unknown mark |
| U3 | closed | Shopper wording; no shortfall KPI; default licence hidden |
| U4 | closed | In-page split from 64rem, tabs below; old `?compare=` opens the split |
| U5 | closed | "Поняли как" line from intent, capacity, purchase mode, correction |
| U6 | closed | Collapsed group with count, compact rows |
| U7 | closed | Trace only in demo mode, every stage named from dictionaries |
| S1 | closed | Menu holds language, theme, demo switch; model and profile only in demo mode. Below 48rem the catalogue and cabinet links also sit in the menu |
| S2 | closed | Header "Каталог"; "Весь каталог" only continues the home shelf |
| S3 | closed | Four live examples: typed text, reading, first product |
| S4 | closed | Footer; four supplier links returned HTTP 200, six category queries returned 4 products each |
| A1 | closed | Order: headline numbers, before/after, failed table, popular |
| A2 | closed | No inner scroll; side by side from 90rem |
| A3 | closed | Row selection and one action "Разобрать аналитиком"; one API call per selected group |
| A4 | closed | One telemetry line, ledger in a disclosure |
| A5 | closed | Plain labels in both dictionaries |
| M1 | closed | Two full result rows at 390x844 |
| B1-B4 | open | Backend, out of scope; the UI shows the API answer unchanged |

## Density

Measured on the preview with the model off, query «замена microsoft office», before the later
overflow fix (price column can now only grow for oversize prices).

| Viewport | Full rows on first screen | Target |
|---|---|---|
| 1440x900 | 4 matches plus the sought product | at least 4 |
| 390x844 | 2 | at least 2 |

## Checks

- `npm run verify`: passed on the final commit's sources (36 rules, 55 test files, 354 tests, build).
  The last commit changed documents and browser specs only; `tsc` and Biome passed on them.
- Extreme data (`node work/audits/ux/break.mjs`, routed responses): results long, one, empty, error
  and analytics long, empty, error at 390 and 1440. Horizontal overflow found on phone and fixed;
  0 px in all 14 cases afterwards. Price overlap and the narrow mobile failure table were fixed after
  that run and not re-shot.
- Playwright suite against 8081: 36 passed, 2 skipped (live model and pending proposal required).
- Motion: reveal reduced to `--dur-base`, pointer only; reduced motion covered by tokens. Checked by
  reading the standards, not by a recorded motion review.

## Shots

- `work/audits/ux/before/`: full set plus `suggest-*.png`.
- `work/audits/ux/break/`: extreme data.
- `work/audits/ux/after-1/`: after set; capture of the demo-mode variant was interrupted.
  Screenshots are not committed.

## Remaining

- README screenshots in `docs/images/` and `docs/for-jury.md` still describe the previous screens.
- No `work/screens/<screen>.md` specs and no `impeccable critique` pass.
- `feat/smart-search` gained three commits during this round. Merge only on the owner's word;
  `context/SESSION.md` there also has newer text.
- No subagents were used.
