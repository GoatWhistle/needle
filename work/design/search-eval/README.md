# Search quality evaluation

Offline evaluation of the storefront prototype search (`work/design/software`): query
interpretation plus the exact/alternatives split, over the 7-product Softline slice.

## How to run

```bash
node work/design/search-eval/evaluate.mjs all work/design/search-eval/results.md
SHOW_FAILURES=1 node work/design/search-eval/evaluate.mjs test
MIN_EXACT_ACCURACY=1 node work/design/search-eval/evaluate.mjs all
```

The harness loads the real prototype scripts in a VM, runs `interpretQuery` and `partition` (the
same path as a submitted query, typo correction included) and compares the result with an oracle.

## Ground truth

`queries.json` labels each query with its **intent** (category, audience, platform, budget, published
price, named products, or `none` for out-of-catalogue), not with expected ids. The oracle in
`evaluate.mjs` derives the expected exact and alternative sets from `data.json` with the product rule:
named products, category and audience select candidates; platform, budget and published price
decide exact versus alternative. The search code never reads the labels.

| Set | n | Written | Role |
|---|---|---|---|
| dev | 80 | before any code change, commit 5093e68 | tuning |
| test | 74 | same commit, failures not inspected until the first full run | held-out |
| fresh | 40 | after all tuning on dev and test, run once untouched | overfitting check |

## Metrics

Primary: **exact-set accuracy**, the share of queries whose exact group equals the oracle set.
Secondary: full accuracy (exact and alternatives both equal), micro precision/recall/F1 of the exact
group, zero-result rate on answerable queries, out-of-catalogue leak rate (any product shown for an
intent `none` query), navigational MRR over exact-then-alternatives, nDCG with gain 2 for exact
and 1 for alternative, p95 latency per query in Node.

## Results

| Metric | dev before | dev after | test before | test first run | test after | fresh before | fresh first run | fresh after |
|---|---|---|---|---|---|---|---|---|
| Exact-set accuracy | 62.5% | 100% | 71.6% | 98.6% | 100% | 75.0% | 90.0% | 95.0% |
| Recall (exact) | 50.3% | 100% | 61.4% | 98.5% | 100% | 66.7% | 91.1% | 100% |
| Precision (exact) | 100% | 100% | 100% | 100% | 100% | 69.8% | 75.9% | 83.3% |
| Zero-result rate, answerable | 41.2% | 0% | 30.8% | 0% | 0% | 25.9% | 3.7% | 0% |
| Out-of-catalogue leak | 0% | 0% | 0% | 0% | 0% | 16.7% | 16.7% | 16.7% |
| Navigational MRR | 0.750 | 1.000 | 0.895 | 1.000 | 1.000 | 0.900 | 1.000 | 1.000 |
| nDCG | 0.626 | 1.000 | 0.722 | 0.993 | 1.000 | 0.750 | 0.900 | 0.950 |

p95 latency stays under 0.6 ms per query; it varies between runs and is not part of the report diff.

**Honest reading.** The held-out figure is the *test first run*, 98.6%: one typo, «офис для бизнеа»,
was matched fuzzily to the name «Р7-Офис. Для бизнеса». The fix (generic name parts are no name
evidence; typo candidates that resolve to one concept are not ambiguous) was made after seeing that
failure, so test "after" is no longer held-out. The fresh set's 90.0% is the clean generalisation
number. Two real misses were fixed afterwards: an unknown verb («поставить») emptied the results,
and a second category word («антивирус для офиса») overrode the first. The two remaining fresh
misses, «дом» and «windows», were labelled out-of-catalogue by us but return home or Windows
programs, both before and after the change. That is arguably the right answer; the labels were kept
as frozen rather than edited after the fact.

## What changed in the search

See `docs/design-decisions.md`, section on query interpretation. Code: `software/query-language.js`,
`software/model.js`, `software/search-matching.js`, vocabulary in `software/{ru,en}.json`.

## Limits

Seven products, 194 queries written by one person who also wrote the code: these numbers measure
coverage of phrasings we thought of, not live user queries. No real query log was available. The
vocabulary is hand-curated; a new category or vendor needs new words. Layout, typo and budget
handling are tested only on the phrasings above.
