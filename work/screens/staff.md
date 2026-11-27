# Search analytics

The staff workspace helps a catalogue specialist identify searches that need attention and open the same wording in buyer search. It uses Needle's existing Onest scale, light and carbon canvases, burgundy links and shared controls.

- Start with activity filters for source (live or synthetic), period (7, 30 or 90 days) and engine (smart or BM25). Defaults follow the metrics API. The overview includes search volume, empty-result share and the share with fewer than four available products. Every share includes its numerator and denominator.
- Put failed searches beside popular queries at desktop widths, with failed searches first on phones. Keep the click and availability signals beside each failed query. Each linked query opens `/search?q=…`. The journal returns the 50 latest failures and up to 20 popular queries.
- Compare published evaluation runs below the activity workspace. The table shows smart search, BM25 and the captured store across four measured shares, with observations by engine. A run picker appears when there is a choice. The published comparison and the activity filters are independent.
- Preserve null evidence. An observed zero has a positive denominator and displays 0%. A share with zero denominator or a missing engine displays an explicit absence label. Use independent skeleton, retry and empty states for the two API calls.
- At widths that cannot fit the comparison, scroll the table inside its labelled region. Wrap long queries and reports and keep interactive rows at least 44 px tall.
