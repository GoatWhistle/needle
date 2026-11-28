import type { Product, SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"

const target = 4

export function useFoundSummary(result: SearchResult) {
  const { t } = useTranslation()
  if (result.available_count === 0) return null
  const products = new Map(
    result.groups.flatMap((group) =>
      group.products.filter((p) => p.available).map((p) => [p.family_id, p] as const),
    ),
  )
  const count = (kinds: readonly string[]) =>
    [...products.values()].filter((p: Product) => kinds.includes(p.role ?? p.verdict)).length
  const exact = count(["exact"])
  const alternatives = count(["replacement", "substitute"])
  const exactText = t("search:exactMatches", { count: exact })
  const alternativeText = t("search:alternateMatches", { count: alternatives })
  function sentence() {
    if (exact && alternatives)
      return t("search:found.both", { exact: exactText, alternatives: alternativeText })
    if (exact) return t("search:found.one", { matches: exactText })
    if (alternatives) return t("search:found.one", { matches: alternativeText })
    return t("search:foundProducts", { count: result.available_count })
  }
  const similar = result.blocks.some((b) => b.kind === "unverified" && b.products.length > 0)
  const below = similar && exact + alternatives < target
  return below ? `${sentence()} ${t("search:found.similarBelow")}` : sentence()
}
