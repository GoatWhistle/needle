# Plan v2: real support-chat phrasing as an evaluation and lexicon source

A hypothesis to test, separate from [plan v1](plan-v1.md). Plan v1 stays the main line; this plan
does not change its order or its frozen evaluation set.

## Hypothesis

Real buyers name products differently from the phrasings we wrote for `eval-set-v1`. A set built
from Softline support chats will expose search failures that v1 misses. Synonyms mined from
those chats will fix part of them without regressions on v1.

The hypothesis is rejected if the current search scores on the chat set about as it does on v1,
or if the mined synonyms give no gain on held-out chat queries. A rejection is published as is.

## Source

- Softline materials for the "Агент поддержки" task, public Google Drive folder
  `https://drive.google.com/drive/folders/1kxvQQf_vvg7ZsmX9dB6Qot8AM7lHgu2U`.
  Their task PDF calls the chats "anonymised support conversations with real questions".
- `чаты поддержки.zip`, file id `1Jp_q2jaci7hN8QEDto6IVcWscRUEdAYH`, about 54 KB. Download with
  `curl -L "https://drive.google.com/uc?export=download&id=<id>"`. It holds three files,
  `buy_part_{1,2,3}_masked.txt`, with 495 records in total.
- Record format, one per line: `#<id> [<topic>] [<store page>] <buyer text>`. Topics include
  "Просто цена конкретного товара", "Конфигурация / спецификация" and "Доступность вендора".
- 322 records come from a vendor/product page. The page is the product the buyer was looking at.
  Overlap with the 9 sample vendors, by first URL segment: kaspersky 40, microsoft 39,
  astralinux 38, kripto-pro 30, npo-echelon 8, anydesk 5. MTS Link, Positive and Cyberprotect are
  almost absent.
- The same folder holds `Mindbox.yml.gz.xml`. It is byte-for-byte our feed (291,988,701 bytes
  uncompressed) and adds nothing. The knowledge base doc is two links. The proposal template is
  out of scope.

## Privacy rules

- Masking is incomplete. People's names, organisation names, INN, licence keys and at least
  one phone fragment remain in the text.
- Raw chats never enter the repository, a commit, a log or a fixture. Keep them in a temporary
  directory outside the worktree.
- Only short product phrases go into the repository: at most 8 words, query-like, with no names,
  organisations, numbers that identify a buyer, licence keys or e-mail and phone traces. A check in
  the build script rejects a phrase that matches those patterns. Review every phrase by eye before
  committing.

## Work

Own worktree and branch `feat/support-chat-queries`, created from the current `feat/smart-search`
HEAD. Owned paths: `backend/benchmarks/eval-set-v2.json`, `backend/benchmarks/support_chats/`,
`backend/data/lexicon/support-chats.json`, and new sections in `docs/validation-plan.md`,
`docs/evidence.md` and `docs/dependencies.md`. Search code, domain rules and `eval-set-v1.json`
are not touched. The main agent or the user merges the branch.

1. **Split before looking closely.** Assign each record to `mine` or `holdout` by a stable hash of
   its id, about 50/50. Synonyms come only from `mine`; the v2 set comes only from `holdout`.
   Record the rule and the counts.
2. **Pre-register.** Before building the set, add a v2 section to `docs/validation-plan.md`:
   source, split rule, selection rules below, metrics (the same as run 1), expected direction and
   the rejection condition from this plan.
3. **Build the v2 set from `holdout`.** Keep records whose page maps to a feed family or category
   by the same rule as v1 (vendor path → `vendorUrl`, product path → position URL → `group_id`).
   Drop blog, basket, order, contact and root pages, plus records with no product mention. From
   each kept record take the phrase the buyer used to name the product, as they wrote it,
   including typos. Reference = the mapped family or category; acceptable set as in v1. Tag each
   case with vendor, topic and whether its vendor is one of the 9. Freeze
   `backend/benchmarks/eval-set-v2.json` with its SHA-256 in the validation plan. The script that
   rebuilds it from the raw files lives in `backend/benchmarks/support_chats/`. It reads the raw
   directory from an argument and fails clearly when it is absent.
4. **Measure the current search on v2 without changes.** Run `run_eval` for the smart engine and
   plain BM25. The store capture is optional; if made, use the same browser method and date it.
   Put the run in `docs/evidence.md` next to run 1. Compare per vendor with v1 and list the failure
   classes found only on v2.
5. **Mine synonym proposals from `mine`.** Candidates are buyer names for products, vendors,
   editions and attributes: for example «ксп», «энидеск», «анидеск», «орел», «воронеж»,
   «смоленск», «тп», «расширенка». For each candidate, record the phrase, its target in the
   catalog, the support count and whether the search already resolves it. R5 holds: one target per
   synonym; an ambiguous word points to a category or is dropped. Write
   `backend/data/lexicon/support-chats.json` with origin `support_chats`.
6. **Check the gain.** Run v2 and v1 again with the proposals loaded. Keep only proposals that
   raise v2 and do not lower any v1 metric. Publish both runs, including proposals that were
   dropped and why.
7. **Record the source** in `docs/dependencies.md`: Softline materials for the support-agent task,
   used for evaluation phrasing and synonyms, raw chats not redistributed.

## Stop and ask the user

- Before step 3, if fewer than 30 holdout records map to the catalog.
- Before merging synonyms into the lexicon that live search uses.
- When a privacy check is in doubt for any phrase.

## Done

`eval-set-v2.json` is frozen with its pre-registration. The current search has been measured on v2.
The synonym proposals have been checked against both sets. `docs/evidence.md` states whether the
hypothesis holds, with numbers and sample sizes. No raw chat text is in Git history:
`git log -p` on the branch has no names, organisations or licence keys.
