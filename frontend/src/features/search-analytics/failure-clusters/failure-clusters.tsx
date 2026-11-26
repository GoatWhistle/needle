import { Link } from "react-router"
import { type MetricsFilters, type SearchMetrics, useAnalysis } from "@/entities/search-analytics"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, Card, EmptyState, SectionHeader } from "@/shared/ui"
import styles from "./failure-clusters.module.css"

interface Props {
  readonly metrics: SearchMetrics
  readonly filters: MetricsFilters
}

export function FailureClusters({ metrics, filters }: Props) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const action = useAnalysis(filters.synthetic, filters.days)
  const clusters = metrics.measurements.clusters
  return (
    <Card as="section" className={styles.panel} aria-labelledby="cluster-heading">
      <SectionHeader
        id="cluster-heading"
        as="h3"
        title={t("staff:activity.failed", { count: metrics.failed })}
        description={t("staff:activity.failedDefinition")}
      />
      {metrics.failures_measured < metrics.searches && (
        <p>{t("staff:activity.historicUnknown", { count: metrics.failures_measured })}</p>
      )}
      {clusters.length ? (
        <ul className={styles.clusters}>
          {clusters.map((c) => (
            <li key={JSON.stringify([c.key, c.absent])}>
              <div>
                <Link to={`/search?${new URLSearchParams({ q: c.query })}`}>
                  <bdi>{c.query}</bdi>
                </Link>
                <small>{t("staff:quality.clusterCount", { count: c.count })}</small>
                {c.absent && (
                  <small className={styles.demand}>{t("staff:quality.absentLabel")}</small>
                )}
              </div>
              {filters.engine === "smart" && (
                <Button
                  variant="secondary"
                  size="compact"
                  icon="frame"
                  disabled={action.isPending}
                  onClick={() => action.mutate(c.key)}
                >
                  {t(
                    action.isPending && action.variables === c.key
                      ? "staff:proposals.analyzing"
                      : "staff:quality.send",
                  )}
                </Button>
              )}
              {action.variables === c.key && (action.isError || action.isSuccess) && (
                <p role="status" className={styles.feedback}>
                  {action.isError
                    ? errorText(action.error)
                    : t("staff:proposals.summary", {
                        count: action.data?.created ?? 0,
                        checked: action.data?.checked ?? 0,
                      })}
                  {action.isSuccess && (
                    <Link to="/staff#staff-analyst">{t("staff:quality.openAnalyst")}</Link>
                  )}
                </p>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <EmptyState icon="empty" title={t("staff:activity.noFailures")} />
      )}
    </Card>
  )
}
