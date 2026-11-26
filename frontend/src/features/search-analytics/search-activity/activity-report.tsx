import type { ReactNode } from "react"
import type { SearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Card, EmptyState, SectionHeader } from "@/shared/ui"
import { MeasuredRatio } from "../measured-ratio/measured-ratio"
import { QueryList, type QueryRow } from "../query-list/query-list"
import styles from "./search-activity.module.css"

interface ActivityReportProps {
  readonly comparison?: ReactNode
  readonly metrics: SearchMetrics
}

export function ActivityReport({ metrics, comparison }: ActivityReportProps) {
  const { t } = useTranslation()
  const { dateTime, integer } = useFormatters()
  const failures: QueryRow[] = metrics.failures.map((item) => ({
    id: item.search_id,
    query: item.query,
    detail: t(item.clicked ? "staff:activity.clicked" : "staff:activity.noClick", {
      count: item.available_count,
    }),
    note: dateTime(item.created_at),
  }))
  const top: QueryRow[] = metrics.top_queries.map((item) => ({
    id: item.query,
    query: item.query,
    detail: integer(item.count),
  }))

  return (
    <div className={styles.section}>
      <dl className={styles.summary}>
        <Card as="div" className={styles.stat}>
          <dt>{t("staff:activity.searches")}</dt>
          <dd>
            <strong>{integer(metrics.searches)}</strong>
          </dd>
        </Card>
        <Card as="div" className={styles.stat}>
          <dt>{t("staff:activity.empty")}</dt>
          <dd>
            <MeasuredRatio share={{ numerator: metrics.empty, denominator: metrics.searches }} />
          </dd>
        </Card>
        <Card as="div" className={styles.stat}>
          <dt>{t("staff:activity.shortfalls")}</dt>
          <dd>
            <MeasuredRatio
              share={{ numerator: metrics.shortfalls, denominator: metrics.shortfalls_measured }}
            />
          </dd>
        </Card>
      </dl>
      {comparison}
      <div className={styles.lists}>
        <Card as="section" className={styles.panel} aria-labelledby="failed-heading">
          <SectionHeader
            id="failed-heading"
            as="h3"
            title={t("staff:activity.failed", { count: metrics.failed })}
            description={t("staff:activity.failedDefinition")}
          />
          {metrics.failures_measured < metrics.searches && (
            <p>{t("staff:activity.historicUnknown", { count: metrics.failures_measured })}</p>
          )}
          {failures.length > 0 ? (
            <QueryList
              label={t("staff:activity.failedList")}
              rows={failures}
              queryLabel={t("staff:activity.query")}
              detailLabel={t("staff:activity.outcome")}
            />
          ) : (
            <EmptyState icon="empty" title={t("staff:activity.noFailures")} />
          )}
        </Card>
        <Card as="section" className={styles.panel} aria-labelledby="popular-heading">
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
