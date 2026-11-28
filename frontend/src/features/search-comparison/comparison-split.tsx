import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { previewSearch, type SearchResult } from "@/entities/catalog"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { ErrorState, Skeleton } from "@/shared/ui"
import styles from "./comparison-split.module.css"
import { EngineColumn } from "./engine-column"

export function ComparisonSplit({
  result,
  customerId,
}: {
  readonly result: SearchResult
  readonly customerId: number | null
}) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const [enter] = useState(() => document.documentElement.dataset.inputModality !== "keyboard")
  const comparison = useQuery({
    queryKey: ["search-comparison", result.query, customerId],
    queryFn: ({ signal }) => previewSearch(result.query, customerId, signal, "baseline"),
    staleTime: 60_000,
    retry: false,
  })
  if (comparison.isError)
    return (
      <ErrorState
        title={t("search:searchError")}
        description={errorText(comparison.error)}
        onRetry={() => void comparison.refetch()}
      />
    )
  return (
    <section className={styles.split} data-reveal={enter} aria-label={t("search:split.title")}>
      <p className={styles.method}>{t("search:split.method")}</p>
      {comparison.data ? (
        <div className={styles.columns}>
          <EngineColumn title={t("search:split.smart")} result={result} includeClarifications />
          <EngineColumn title={t("search:split.baseline")} result={comparison.data} />
        </div>
      ) : (
        <Skeleton lines={6} />
      )}
    </section>
  )
}
