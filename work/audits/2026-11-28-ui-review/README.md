# Plan V5 stand verification

Checked on 28 November 2026 against the seeded Compose stand at `http://127.0.0.1:8080`.
The screenshot matrix covers 390 and 1440 px in both themes. The 375 px captures cover the phone tasks and cabinet tables. Both sides use the same catalogue. The [benchmark evidence](../../../docs/evidence.md#как-проверена-выдача-v5) records the paired ranking and cold-start observations.

| ID | Before | After | Status and observed outcome |
|---|---|---|---|
| S1 | [Office empty](mobile-375-light/09-empty.png) | [Linux office](after/linux-375-light.png) | Fixed. The three office phrasings produce the same Linux constraint. The catalog yields an explained shortfall. [Independent controls](linux-controls.md) |
| S2 | [Empty state](mobile-375-light/09-empty.png) | [Actions](after/linux-375-light.png) | Fixed. Removing the OS condition displays the count from the API. The nearby categories and examples open searches. |
| S3 | [Before request](../../../backend/data/evaluation/plan-v5-after/cold-start.json) | [After request](../../../backend/data/evaluation/plan-v5-after/cold-start.json) | Fixed. Startup primes the search path. The pair has one first request per build. |
| R1 | [Closed clarification](mobile-375-light/04-results.png) | [Desktop first screen](after/demo-results-1440-light.png) | Fixed. The exact offer and four clarification rows fit. |
| R2 | [License cards](mobile-375-light/05-clarify.png) | [License conditions](after/antivirus-375-light.png) | Fixed. The row states the listed and requested quantities or which condition still needs evidence. No linear price is asserted for these offers. |
| R3 | [Results and supplements](before/antivirus-1440-light-full.png) | [Shared row and tile](after/antivirus-1440-light-full.png) | Fixed. Matches, clarifications, promotions, complements and the storefront use the same product card. |
| R4 | [Desktop layout](before/antivirus-1440-light.png) | [Desktop layout](after/demo-results-1440-light.png) | Fixed. Offer facts occupy the center. External links and variant actions sit with the price. |
| R5 | [Recommendations and promotions](before/antivirus-1440-light-full.png) | [Related offers](after/antivirus-1440-light-full.png) | Fixed. A complement identifies the offer behind the price. The unrelated promotion is absent for the antivirus query. |
| R6 | [Original heading](mobile-375-light/04-results.png) | [Interpretation line](after/antivirus-375-light.png) | Fixed. The requirement sits under the query title. |
| R7 | [Original suggestion](mobile-375-light/03-typeahead.png) | [Family minimum](after/suggestions-375-light.png) | Fixed. Kaspersky Standard shows the storefront minimum, including «от». |
| D1 | [Store menu](mobile-375-light/01-menu.png) | [Header demo control](after/demo-375-light.png) | Fixed. The demo entry is visible beside buyer navigation. Its search controls sit under the heading. |
| D2 | [Old split](mobile-375-light/08-scrolled.png) | [Same query comparison](after/comparison-1440-light.png) | Fixed. Needle shows the current offer and four clarification rows. Both columns identify each product category. |
| M1 | [Narrow failure row](mobile-375-light/15-xspider.png) | [Stacked failure row](after/xspider-375-light.png) | Fixed. Query, count, reason, status and selection fit. |
| M2 | [Clipped comparison](mobile-375-light/14-table.png) | [Metric pairs](after/synthetic-375-light.png) | Fixed. Both values and the delta are readable on mobile. |
| M3 | [Anchor and ring](mobile-375-light/12-analyst.png) | [Staff analyst](after/staff-analyst-390-light.png) | Fixed. The header stays in view and programmatic heading focus has no square ring. |
| M4 | [Engine tabs](mobile-375-light/08-scrolled.png) | [Parallel comparison](after/comparison-375-light.png) | Fixed. Both columns are visible at 375 and 1440 px. |
| M5 | [Room for one card](mobile-375-light/04-results.png) | [Mobile first screen](after/antivirus-375-light.png) | Fixed. Four complete rows fit at 375 × 812 px. |
| M6 | [Wrapped suggestions](mobile-375-light/03-typeahead.png) | [Compact suggestions](after/suggestions-375-light.png) | Fixed. The publisher uses one line. The name uses at most two. The list has its own scroll area. |
| M7 | [Mobile buyer header](before/home-390-light.png) | [Catalog entry and partial next category](after/home-375-light.png) | Fixed. The top-level catalog entry is available on mobile. |
| M8 | [Existing actions](mobile-375-light/04-results.png) | [Target geometry](after/geometry.json) | Fixed on the checked routes at 375 px. |
| M9 | [Small labels](mobile-375-light/14-table.png) | [Text geometry](after/geometry.json) | Fixed on the checked routes at 375 px. |
| A1 | [KPI blocks](mobile-375-light/11-staff-full.png) | [Activity metrics](after/staff-overview-390-light-full.png) | Fixed. Activity states its source and sample size. Frozen runs have their own heading and sample. |
| A2 | [Run 6 default](mobile-375-light/13-runs.png) | [Current rules run](after/runs-375-light.png) | Fixed. The selector and overview use the most recent published run for the stand mode. Historical runs remain selectable. |
| A3 | [Raw query lists](mobile-375-light/11-staff-full.png) | [Grouped lists](after/staff-overview-390-light-full.png) | Fixed. Normalized intent groups expand to raw variants with counts and show decoded layout where recorded. Unresolved intents retain their own group. |
| A4 | [Activity before](before/staff-overview-390-light-full.png) | [Daily trend](after/trend-375-light.png) | Fixed. Counts use the selected cohort, engine and period. |
| A5 | [Failure actions before](mobile-375-light/11-staff-full.png) | [Selection on the analyst tab](after/analyst-selection-375-light.png) | Fixed. Selected queries carry into the analyst tab. |
| A6 | [Old action styling](mobile-375-light/12-analyst.png) | [Staff view](after/staff-analyst-390-light.png) | Fixed for table links. The later task removed the model switch, superseding its off-state styling. |
| X1 | [Original landing](before/home-390-light.png) | [First-visit defaults](after/geometry.json) | Fixed. English browser preferences start in Russian. |
| X2 | [Result copy](before/antivirus-1440-light-full.png) | [English result](after/antivirus-1440-dark-en.png) | Fixed. UI reasons are localized and catalog values retain their source language. |
| X3 | [Original landing](before/home-390-light.png) | [First-visit defaults](after/geometry.json) | Fixed. A dark browser preference starts in light on a fresh profile. |
| X4 | [Empty inbox](mobile-375-light/09-empty.png) | [Storefront recovery](after/linux-375-light.png) | Fixed. The inline empty state uses storefront type, dividers and actions. |

## Edge cases

The [browser harness](../ux/break.mjs) injects data at the same API boundary as the live catalogue. It covers long unbroken words, localized product and category names, a one-product list, missing prices and URLs, billion-scale counts, empty reports and HTTP errors. The first pass reproduced comparison overflow. The revised comparison uses bounded columns and wraps the corrected query. [Initial measurements](edges-baseline/geometry.json) · [Final measurements](edges/geometry.json)

## Checks

- Frontend verify passed 36 repository rules, type checking, lint, 372 tests and the production build. Ruff and mypy passed with 443 backend unit and 10 integration tests.
- The Compose browser pass covered P0's four browser cases, demo navigation, staff navigation and the variant drawer. The category shortcut check verifies the requested category query and available results.
- The English checks covered both requested widths and themes. The analyst flow captured the request for a selected query using a stubbed response to preserve the review queue. The removal of the Linux condition was tested against the real search response. [Scenario results](after/scenario-checks.json)
- The synthetic journal supplied 66 distinct sessions and 72 searches in the selected seven days. Daily totals matched the period totals. A local visitor-journal check preserved the decoded form `astra linux` beside `фыекф дштгч`.
- The trend follows `storytelling-with-data`. There is no separate `dataviz` skill in this checkout.

## Repeat the captures

```bash
BASE_URL=http://127.0.0.1:8080 node work/audits/ux/capture.mjs ../2026-11-28-ui-review/after
node work/audits/2026-11-28-ui-review/mobile.mjs after
node work/audits/2026-11-28-ui-review/cabinet.mjs after
BASE_URL=http://127.0.0.1:8080 node work/audits/ux/break.mjs ../2026-11-28-ui-review/edges
```
