import type { ReactNode } from "react"
import {
  type MetricsFilters,
  type SearchMetrics,
  useSearchMetrics,
} from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Card, EmptyState, SectionHeader } from "@/shared/ui"
import { FailureClusters } from "../failure-clusters/failure-clusters"
import { QueryList } from "../query-list/query-list"
import { TrafficMeasures } from "../traffic-measures/traffic-measures"
import { DailyTrend } from "./daily-trend"
import styles from "./search-activity.module.css"

interface Props {
  readonly comparison?: ReactNode
  readonly metrics: SearchMetrics
  readonly filters: MetricsFilters
  readonly takenAt: number
}

export function ActivityReport({ metrics, comparison, filters, takenAt }: Props) {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  const comparable = filters.synthetic && filters.engine === "smart"
  const before = useSearchMetrics({ ...filters, engine: "baseline" }, comparable)
  const top = metrics.popular_intents
    ? metrics.popular_intents.map((item) => ({
        id: item.key,
        query: item.query,
        detail: integer(item.count),
        variants: item.variants,
      }))
    : metrics.top_queries.map((item) => ({
        id: item.query,
        query: item.query,
        detail: integer(item.count),
      }))
  const sample = t(filters.synthetic ? "staff:kpi.sourceSynthetic" : "staff:kpi.sourceLive")
  return (
    <div className={styles.section}>
      {metrics.sessions != null && (
        <p>
          {t("staff:kpi.sessionSample", {
            source: sample,
            count: metrics.sessions,
            days: filters.days,
          })}
        </p>
      )}
      <TrafficMeasures
        metrics={metrics}
        baseline={comparable ? before.data : undefined}
        days={filters.days}
        takenAt={takenAt}
        samplePrefix={`${sample}. `}
      />
      <DailyTrend daily={metrics.daily} />
      {comparison}
      <div className={styles.lists}>
        <FailureClusters key={JSON.stringify(filters)} metrics={metrics} filters={filters} />
        <Card as="div" className={styles.panel}>
          <SectionHeader id="popular-heading" as="h3" title={t("staff:activity.popular")} />
          {top.length > 0 ? (
            <QueryList
              label={t("staff:activity.popular")}
              rows={top}
              queryLabel={t("staff:activity.query")}
              detailLabel={t("staff:activity.searches")}
            />
          ) : (
            <EmptyState
              icon="empty"
              title={t("staff:activity.noSearches")}
              description={t("staff:activity.tryFilters")}
            />
          )}
        </Card>
      </div>
    </div>
  )
}
