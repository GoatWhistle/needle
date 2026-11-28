import { Link } from "react-router"
import type { Proposal, SearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Button, Checkbox, StatusBadge, type StatusTone } from "@/shared/ui"
import styles from "./failure-clusters.module.css"
import { failureReason, failureStatus } from "./failure-state"

const reasons = {
  absent: "staff:failures.reason.absent",
  empty: "staff:failures.reason.empty",
  abandoned: "staff:failures.reason.abandoned",
  unmatched: "staff:failures.reason.unmatched",
  unrecorded: "staff:failures.reason.unrecorded",
} as const

const decisions = {
  absent_in_feed: ["staff:gaps.status.absent", "warning"],
  present: ["staff:gaps.status.present", "success"],
  insufficient_data: ["staff:gaps.status.open", "neutral"],
} as const

const statuses = {
  pending: ["staff:failures.status.pending", "warning"],
  accepted: ["staff:failures.status.accepted", "success"],
  rejected: ["staff:failures.status.rejected", "neutral"],
  checked: ["staff:failures.status.checked", "neutral"],
  open: ["staff:failures.status.open", "neutral"],
  unknown: ["staff:failures.status.unknown", "neutral"],
} as const satisfies Record<string, readonly [string, StatusTone]>

interface FailureTableProps {
  readonly metrics: SearchMetrics
  readonly proposals: readonly Proposal[] | undefined
  readonly attempts: readonly Record<string, unknown>[] | undefined
  readonly selected: ReadonlySet<string> | null
  readonly onOpen: (cluster: SearchMetrics["measurements"]["clusters"][number]) => void
  readonly onSelect: (selected: ReadonlySet<string>) => void
}

export function FailureTable({
  metrics,
  proposals,
  attempts,
  selected,
  onSelect,
  onOpen,
}: FailureTableProps) {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  const clusters = metrics.measurements.clusters
  const keys = [...new Set(clusters.map((cluster) => cluster.key))]
  function toggle(key: string) {
    const next = new Set(selected)
    if (!next.delete(key)) next.add(key)
    onSelect(next)
  }
  return (
    <table className={styles.table} aria-labelledby="cluster-heading">
      <thead>
        <tr>
          {selected && (
            <th scope="col" className={styles.pick}>
              <Checkbox
                label={<span className="visually-hidden">{t("staff:failures.selectAll")}</span>}
                checked={keys.length > 0 && keys.every((key) => selected.has(key))}
                onChange={(event) => onSelect(new Set(event.target.checked ? keys : []))}
              />
            </th>
          )}
          <th scope="col">{t("staff:activity.query")}</th>
          <th scope="col">{t("staff:failures.count")}</th>
          <th scope="col">{t("staff:failures.why")}</th>
          <th scope="col">{t("staff:failures.state")}</th>
        </tr>
      </thead>
      <tbody>
        {clusters.map((cluster) => {
          const [label, tone] = cluster.outcome
            ? decisions[cluster.outcome]
            : statuses[failureStatus(cluster.query, proposals, attempts)]
          return (
            <tr key={cluster.key}>
              {selected && (
                <td className={styles.pick}>
                  <Checkbox
                    label={
                      <span className="visually-hidden">
                        {t("staff:failures.select", { query: cluster.query })}
                      </span>
                    }
                    checked={selected.has(cluster.key)}
                    onChange={() => toggle(cluster.key)}
                  />
                </td>
              )}
              <th scope="row" className={styles.term}>
                {selected ? (
                  <Button
                    variant="ghost"
                    size="compact"
                    icon="search"
                    className={styles.review}
                    onClick={() => onOpen(cluster)}
                  >
                    <bdi>{cluster.query}</bdi>
                  </Button>
                ) : (
                  <Link
                    className={styles.query}
                    to={`/search?${new URLSearchParams({ q: cluster.query })}`}
                  >
                    <bdi>{cluster.query}</bdi>
                  </Link>
                )}
              </th>
              <td className={styles.count}>{integer(cluster.count)}</td>
              <td className={styles.reason} data-demand={cluster.absent}>
                {t(reasons[failureReason(cluster, metrics.failures)])}
              </td>
              <td className={styles.state}>
                <StatusBadge tone={tone}>{t(label)}</StatusBadge>
              </td>
            </tr>
          )
        })}
      </tbody>
    </table>
  )
}
