import { useState } from "react"
import { Link } from "react-router"
import {
  type MetricsFilters,
  type SearchMetrics,
  useClusterAnalysis,
  useProposals,
} from "@/entities/search-analytics"
import { useAnalysisAttempts } from "@/entities/search-analytics/analysis-attempts"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, Card, EmptyState, SectionHeader } from "@/shared/ui"
import { FailureDetail } from "../failure-detail/failure-detail"
import styles from "./failure-clusters.module.css"
import { FailureTable } from "./failure-table"

interface Props {
  readonly metrics: SearchMetrics
  readonly filters: MetricsFilters
}

export function FailureClusters({ metrics, filters }: Props) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const action = useClusterAnalysis(filters.synthetic, filters.days)
  const proposals = useProposals(filters.synthetic)
  const attempts = useAnalysisAttempts(filters.synthetic)
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set())
  const [group, setGroup] = useState<{ key: string; query: string } | null>(null)
  const [detailOpen, setDetailOpen] = useState(false)
  const actionable = filters.engine === "smart"
  return (
    <Card as="section" className={styles.panel} aria-labelledby="cluster-heading">
      <div className={styles.heading}>
        <SectionHeader
          id="cluster-heading"
          as="h3"
          title={t("staff:activity.failed", { count: metrics.failed })}
          description={t("staff:activity.failedDefinition")}
        />
        {actionable && metrics.measurements.clusters.length > 0 && (
          <div className={styles.action}>
            <span className={styles.selected}>
              {t("staff:failures.selected", { count: selected.size })}
            </span>
            <Button
              icon="frame"
              pending={action.isPending}
              disabled={selected.size === 0}
              onClick={() => action.mutate([...selected])}
            >
              {t("staff:failures.review")}
            </Button>
          </div>
        )}
      </div>
      {actionable && metrics.measurements.clusters.length > 0 && (
        <p className={styles.selected}>
          {t("staff:failures.nextStep")}{" "}
          {selected.size > 0 && (
            <Link
              to="/staff#staff-analyst"
              state={{ failureKeys: [...selected] }}
              className={styles.query}
            >
              {t("staff:failures.review")}
            </Link>
          )}
        </p>
      )}
      <p role="status" className={styles.feedback}>
        {action.isError && errorText(action.error)}
        {action.isSuccess && (
          <>
            {t("staff:proposals.summary", {
              count: action.data.created,
              checked: action.data.checked,
            })}{" "}
            <Link to="/staff#staff-analyst">{t("staff:quality.openAnalyst")}</Link>
          </>
        )}
      </p>
      {metrics.failures_measured < metrics.searches && (
        <p>{t("staff:activity.historicUnknown", { count: metrics.failures_measured })}</p>
      )}
      {metrics.measurements.clusters.length ? (
        <FailureTable
          metrics={metrics}
          proposals={proposals.data}
          attempts={attempts.data}
          selected={actionable ? selected : null}
          onSelect={setSelected}
          onOpen={(cluster) => {
            setGroup(cluster)
            setDetailOpen(true)
          }}
        />
      ) : (
        <EmptyState icon="empty" title={t("staff:activity.noFailures")} />
      )}
      {group && (
        <FailureDetail
          key={group.key}
          group={group}
          open={detailOpen}
          synthetic={filters.synthetic}
          days={filters.days}
          onClose={() => setDetailOpen(false)}
        />
      )}
    </Card>
  )
}
