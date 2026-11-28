import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { compareSearch } from "@/entities/catalog"
import { useMediaQuery } from "@/shared/hooks"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { ErrorState, Segmented, Skeleton } from "@/shared/ui"
import styles from "./comparison-split.module.css"
import { EngineColumn } from "./engine-column"

const engines = ["smart", "baseline"] as const
const titles = { smart: "search:split.smart", baseline: "search:split.baseline" } as const

export function ComparisonSplit({
  query,
  customerId,
}: {
  readonly query: string
  readonly customerId: number | null
}) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const wide = useMediaQuery("(min-width: 64rem)")
  const [tab, setTab] = useState<(typeof engines)[number]>("smart")
  const [enter] = useState(() => document.documentElement.dataset.inputModality !== "keyboard")
  const report = useQuery({
    queryKey: ["search-comparison", query, customerId],
    queryFn: ({ signal }) => compareSearch(query, customerId, signal),
    staleTime: 60_000,
    retry: false,
  })
  if (report.isError)
    return (
      <ErrorState
        title={t("search:searchError")}
        description={errorText(report.error)}
        onRetry={() => void report.refetch()}
      />
    )
  return (
    <section className={styles.split} data-reveal={enter} aria-label={t("search:split.title")}>
      <p className={styles.method}>{t("search:split.method")}</p>
      {!wide && (
        <Segmented
          label={t("search:split.engine")}
          value={tab}
          onChange={setTab}
          options={engines.map((value) => ({ value, label: t(titles[value]) }))}
        />
      )}
      {report.data ? (
        <div className={styles.columns}>
          {engines
            .filter((engine) => wide || engine === tab)
            .map((engine) => (
              <EngineColumn key={engine} title={t(titles[engine])} result={report.data[engine]} />
            ))}
        </div>
      ) : (
        <Skeleton lines={6} />
      )}
    </section>
  )
}
