# Assortment review on the isolated stand

28 November 2026, Moscow time. Frontend 8081, backend 8001, PostgreSQL 55433. Language model and speech recognition disabled.

- In the storefront, searched for “1c бухгалтерия для новой компании”, then “Astra Linux” and clicked Astra Linux Special Edition. The new group was open in the already loaded staff overview 8.4 seconds after the first search entered the journal.
- Searched the uppercase-C formulation from a second browser session. The detail showed both formulations, two sessions, two searches, and the follow-up click. The live catalog check suggested a missing product line.
- Saved insufficient evidence and verified the confirmed list stayed empty. Saved missing from the feed, opened the confirmed list, and downloaded the CSV.
- Searched “пингвин 74 корпоративная лицензия” in the storefront. It returned an empty result. Chose Astra Linux Special Edition in the review form and saw the pending synonym in the existing queue. The confirmed list kept only the 1C gap.
- Restarted the backend service and reopened the staff details and confirmed list. Downloaded the CSV again. It retained the original decision timestamp, both formulations, two sessions, two searches, and the basis. The exports matched byte for byte. SHA-256 `082b0ee44256ece67bf7d286fd7ee0173945b23fd345b4c4e3af497804f1b22b`.

## Screenshots

Both surfaces were checked for horizontal overflow and with axe across the matrix.

| Width | Theme | Language | Group detail | Confirmed gaps |
|---|---|---|---|---|
| 375 | Light | RU | [Detail](detail-375-light-ru.png) | [Gaps](gaps-375-light-ru.png) |
| 375 | Light | EN | [Detail](detail-375-light-en.png) | [Gaps](gaps-375-light-en.png) |
| 375 | Dark | RU | [Detail](detail-375-dark-ru.png), [form](decision-form-375-dark-ru.png) | [Gaps](gaps-375-dark-ru.png) |
| 375 | Dark | EN | [Detail](detail-375-dark-en.png) | [Gaps](gaps-375-dark-en.png) |
| 1440 | Light | RU | [Detail](detail-1440-light-ru.png) | [Gaps](gaps-1440-light-ru.png) |
| 1440 | Light | EN | [Detail](detail-1440-light-en.png) | [Gaps](gaps-1440-light-en.png) |
| 1440 | Dark | RU | [Detail](detail-1440-dark-ru.png) | [Gaps](gaps-1440-dark-ru.png) |
| 1440 | Dark | EN | [Detail](detail-1440-dark-en.png) | [Gaps](gaps-1440-dark-en.png) |
