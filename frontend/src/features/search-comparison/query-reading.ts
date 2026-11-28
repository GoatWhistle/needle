import type { SearchResult } from "@/entities/catalog"

const corrections = {
  layout: "search:understood.layout",
  transliteration: "search:understood.transliteration",
  spelling: "search:understood.spelling",
} as const

export function readingOf(result: SearchResult) {
  const correction = result.corrected_query
  if (correction) return { text: correction.text, note: corrections[correction.kind] }
  const capacity = result.intent.constraints?.capacity?.[0]
  if (capacity) {
    return { text: "", capacity, note: "search:ledger.byCapacity" as const }
  }
  const category = result.groups.flatMap((group) => group.products)[0]?.category
  if (!category) return null
  return { text: category, note: "search:ledger.byTask" as const }
}
