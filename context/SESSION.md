# Session state

Updated: 2026-11-27

## Explicit user instructions

2026-11-27: «посмотри решение и поиск, улучши настолько насколько можешь. Сделай максимально эффективно и выбей лучшие метрики»
2026-11-27: «давай еще»; then «давай еще лучше, улучши как можешь»

## Current state

- Task: storefront search quality, round 3 done (holdout 93.8% clean, noise 99.6%); report in `work/design/search-eval/README.md`
- Branch and revision: feat/search-quality, see `git log` (round 3 commits after 247afe8)
- Stand: prototype search in `work/design/software`; backend has no search endpoint

## How to continue

Collect real query phrasings to replace self-written eval sets (409 self-written queries now); gate is MIN_EXACT_ACCURACY=0.98 because of one stress label conflict; move search to a backend use case when the catalogue grows.

## Pitfalls already hit

Scripts are concatenated into one <script>: top-level const in a file loaded after model.js is in TDZ when parseQuery runs at load, so query-language.js loads first and uses var.

## Left, in order

1. Fix pre-existing `work/design/checks/discovery.mjs` failure (mobile suggestion list bottom edge).

## Red checks

`node work/design/checks/discovery.mjs`: `#suggestions` bottom not at viewport edge; fails on 5604c17 too. Same for `loading.mjs` (WebKit 375px) and `adaptation.mjs` (timeout).
