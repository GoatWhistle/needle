import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { type ResultGroup, recordClick, type SearchResult } from "@/entities/catalog"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { Button, EmptyState, ErrorState, SectionHeader } from "@/shared/ui"
import { GroupAvailability } from "./group-availability"
import { LicenseConditions } from "./license-conditions"
import { ProductRow } from "./product-row"
import { QueryCorrection } from "./query-correction"
import styles from "./results.module.css"
import { SearchTrace } from "./search-trace"

const blockTitles = {
  promotion: "search:promotion",
  requested: "search:sought",
  complements: "search:complements",
  unverified: "search:unverifiedOffers",
} as const

const groupKeys = {
  hardware: "search:hardware",
  software: "search:software",
  results: "search:results",
} as const

export function Results({ result }: { result: SearchResult }) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const format = useFormatters()
  const products = new Map(
    result.groups.flatMap((group) =>
      group.products.filter((p) => p.available).map((p) => [p.family_id, p] as const),
    ),
  )
  const exact = [...products.values()].filter((p) => (p.role ?? p.verdict) === "exact").length
  const alternatives = [...products.values()].filter((p) =>
    ["replacement", "substitute"].includes(p.role ?? p.verdict),
  ).length
  const matches = [
    exact ? t("search:exactMatches", { count: exact }) : "",
    alternatives ? t("search:alternateMatches", { count: alternatives }) : "",
  ].filter(Boolean)
  const found = t("search:foundProducts", { count: result.available_count })
  const client = useQueryClient()
  const empty = result.groups.every((group) => group.products.length === 0)
  const [selected, setSelected] = useState<number | null>(null)
  const click = useMutation({
    mutationFn: (id: number) => recordClick(result.search_id, id),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["search-metrics"] })
    },
  })
  function groupName(group: ResultGroup) {
    if (
      [t("search:serverTerm"), "server"].includes(result.intent.normalized.toLowerCase()) ||
      result.intent.normalized === t("search:serverTerm", { lng: "ru" })
    ) {
      if (group.label === "hardware") return t("search:servers")
      if (group.label === "software") return t("search:serverSoftware")
    }
    const key = groupKeys[group.label as keyof typeof groupKeys]
    return key ? t(key) : (group.products[0]?.category ?? group.label)
  }
  return (
    <div className={styles.results}>
      <header className={styles.heading}>
        <div>
          <SectionHeader
            id="search-query"
            title={
              result.corrected_query
                ? t("search:correctedHeading", { query: result.corrected_query.text })
                : result.query
            }
          />
          {result.corrected_query && <QueryCorrection result={result} />}
          <LicenseConditions constraints={result.intent.constraints} />
          {result.available_count > 0 && (
            <p>
              {matches.length
                ? t("search:resultsSummary", { total: found, matches: format.list(matches) })
                : found}
            </p>
          )}
        </div>
        <SearchTrace trace={result.trace} />
      </header>
      {result.ambiguous && (
        <section className={styles.clarify}>
          <SectionHeader id="search-clarification" as="h3" title={t("search:clarify")} />
          <div className={styles.choices}>
            <Button
              variant={selected === null ? "primary" : "secondary"}
              icon="layers"
              aria-pressed={selected === null}
              onClick={() => setSelected(null)}
            >
              {t("search:all")}
            </Button>
            {result.groups.map((g, i) => (
              <Button
                key={g.label + g.category_id}
                icon="layers"
                aria-pressed={selected === i}
                variant={selected === i ? "primary" : "secondary"}
                onClick={() => setSelected(i)}
              >
                {groupName(g)}
              </Button>
            ))}
          </div>
        </section>
      )}
      {click.isError && (
        <ErrorState
          title={t("search:clickError")}
          description={errors(click.error)}
          onRetry={() => click.mutate(click.variables)}
        />
      )}
      {result.groups.map((g, i) => {
        if (empty || (selected !== null && selected !== i)) return null
        const sought = g.products.find((p) => p.role === "requested")
        const groupHeading =
          result.ambiguous || result.first_category !== null || g.label !== "results"
        const title =
          g.label === "results" && result.first_category !== null
            ? (g.products.find((p) => p.category_id === result.first_category)?.category ??
              groupName(g))
            : groupName(g)
        return (
          <section className={styles.section} key={g.label + g.category_id}>
            {groupHeading && <SectionHeader id={`group-${i}`} title={title} />}
            <GroupAvailability group={g} />
            {sought && (
              <div className={styles.sought}>
                <ProductRow product={sought} onClick={click.mutate} showVerdict />
              </div>
            )}
            <div className={styles.grid}>
              {g.products
                .filter((p) => p !== sought)
                .map((p) => (
                  <ProductRow
                    key={p.family_id}
                    product={p}
                    onClick={click.mutate}
                    matched={result.intent.attributes}
                    showVerdict
                  />
                ))}
            </div>
          </section>
        )
      })}
      {empty && (
        <EmptyState
          icon="empty"
          title={t(
            result.intent.constraints?.purchase?.length
              ? "search:noVerifiedOffers"
              : "search:empty",
          )}
          description={t("search:emptyHint")}
        />
      )}
      {result.blocks.map((b) => (
        <section className={styles.section} key={b.kind + b.reason + b.products[0]?.family_id}>
          <SectionHeader
            id={`block-${b.kind}-${b.products[0]?.family_id}`}
            title={t(blockTitles[b.kind as keyof typeof blockTitles] ?? "search:complements")}
          />
          {b.reason && <p lang="ru">{b.reason}</p>}
          <div className={styles.grid}>
            {b.products.map((p) => (
              <ProductRow
                key={p.family_id}
                product={p}
                onClick={click.mutate}
                showVerdict={false}
              />
            ))}
          </div>
        </section>
      ))}
    </div>
  )
}
