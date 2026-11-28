import { useMutation, useQueryClient } from "@tanstack/react-query"
import { type ReactNode, useState } from "react"
import { recordClick, type SearchResult } from "@/entities/catalog"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Banner, EmptyState, ErrorState, SectionHeader } from "@/shared/ui"
import { ResultBlocks } from "./result-blocks"
import { ResultGroups } from "./result-groups"
import styles from "./results.module.css"
import { Understanding } from "./understanding"
import { useFoundSummary } from "./use-found-summary"

interface ResultsProps {
  readonly result: SearchResult
  readonly reveal?: boolean
  readonly tools?: ReactNode
  readonly replacement?: ReactNode
}

export function Results({ result, reveal = false, tools, replacement }: ResultsProps) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const summary = useFoundSummary(result)
  const client = useQueryClient()
  const empty = result.groups.every((group) => group.products.length === 0)
  const missing = result.absence
  const absenceTitle = missing?.name
    ? t(missing.kind === "absent" ? "search:missingFamily" : "search:noMatchingLicense", {
        name: missing.name,
      })
    : null
  const hasRequested = result.groups.some((group) =>
    group.products.some((p) => p.role === "requested"),
  )
  const [enter] = useState(
    () => reveal && document.documentElement.dataset.inputModality !== "keyboard",
  )
  const click = useMutation({
    mutationFn: (id: number) => recordClick(result.search_id, id),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["search-metrics"] })
    },
  })
  return (
    <div className={styles.results} data-reveal={enter}>
      <header className={styles.heading}>
        <div className={styles.summary}>
          <SectionHeader id="search-query" title={<span lang="ru">{result.query}</span>} />
          <Understanding result={result} />
          {summary && <p>{summary}</p>}
        </div>
        {tools && <div className={styles.tools}>{tools}</div>}
      </header>
      {click.isError && (
        <ErrorState
          title={t("search:clickError")}
          description={errors(click.error)}
          onRetry={() => click.mutate(click.variables)}
        />
      )}
      {replacement ?? (
        <>
          {absenceTitle && !empty && !hasRequested && <Banner title={absenceTitle} />}
          <ResultGroups result={result} onClick={click.mutate} />
          {empty && (
            <EmptyState
              icon="empty"
              title={
                absenceTitle ??
                t(
                  result.intent.constraints?.purchase?.length
                    ? "search:noVerifiedOffers"
                    : "search:empty",
                )
              }
              description={t("search:emptyHint")}
            />
          )}
          <ResultBlocks blocks={result.blocks} onClick={click.mutate} />
        </>
      )}
    </div>
  )
}
