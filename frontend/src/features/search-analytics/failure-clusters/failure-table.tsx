import { Link } from "react-router"
import type { Proposal, SearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Button, Checkbox, StatusBadge, type StatusTone } from "@/shared/ui"
import { IntentReading, IntentVariants } from "../query-list/intent-variants"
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
  const byKey = new Map(clusters.map((cluster) => [cluster.key, cluster]))
  const grouped =
    metrics.failed_intents ??
    clusters.map((cluster) => ({
      key: cluster.key,
      query: cluster.query,
      count: cluster.count,
      variants: [{ key: cluster.key, query: cluster.query, count: cluster.count, decoded: null }],
    }))
  function toggle(groupKeys: readonly string[], shownAsSelected: boolean) {
    const next = new Set(selected)
    for (const key of groupKeys) {
      if (shownAsSelected) next.delete(key)
      else next.add(key)
    }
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
          <th scope="col" className={styles.countHead}>
            {t("staff:failures.count")}
          </th>
          <th scope="col" className={styles.reasonHead}>
            {t("staff:failures.why")}
          </th>
          <th scope="col" className={styles.stateHead}>
            {t("staff:failures.state")}
          </th>
        </tr>
      </thead>
      <tbody>
        {grouped.map((group) => {
          const members = group.variants.flatMap((variant) => {
            const cluster = byKey.get(variant.key)
            return cluster ? [cluster] : []
          })
          const cluster = members[0]
          if (!cluster) return null
          const groupKeys = [...new Set(members.map((member) => member.key))]
          const checked = groupKeys.every((key) => selected?.has(key))
          const outcome = members.every((member) => member.outcome === cluster.outcome)
            ? cluster.outcome
            : null
          const state = failureStatus(cluster.query, proposals, attempts)
          const [label, tone] = outcome
            ? decisions[outcome]
            : statuses[
                members.every(
                  (member) => failureStatus(member.query, proposals, attempts) === state,
                )
                  ? state
                  : "open"
              ]
          const reason = failureReason(cluster, metrics.failures)
          const reasonKey = members.every(
            (member) => failureReason(member, metrics.failures) === reason,
          )
            ? reasons[reason]
            : "staff:failures.reason.mixed"
          return (
            <tr key={group.key}>
              {selected && (
                <td className={styles.pick}>
                  <Checkbox
                    label={
                      <span className="visually-hidden">
                        {t("staff:failures.select", { query: cluster.query })}
                      </span>
                    }
                    checked={checked}
                    onChange={() => toggle(groupKeys, checked)}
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
                    <IntentReading query={group.query} decoded={group.variants[0]?.decoded} />
                  </Button>
                ) : (
                  <Link
                    className={styles.query}
                    to={`/search?${new URLSearchParams({ q: group.query })}`}
                  >
                    <IntentReading query={group.query} decoded={group.variants[0]?.decoded} />
                  </Link>
                )}
                <IntentVariants variants={group.variants} />
              </th>
              <td className={styles.count}>{integer(group.count)}</td>
              <td className={styles.reason} data-demand={cluster.absent}>
                {t(reasonKey)}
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
