import type { SearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Card } from "@/shared/ui"
import styles from "./traffic-measures.module.css"

function fraction(numerator: number, denominator: number) {
  return denominator > 0 ? numerator / denominator : null
}

function difference(metrics: SearchMetrics, baseline: SearchMetrics | undefined) {
  if (
    !baseline ||
    metrics.searches !== baseline.searches ||
    !metrics.failures_measured ||
    metrics.failures_measured !== baseline.failures_measured
  )
    return null
  return Math.round(((metrics.failed - baseline.failed) * 1000) / metrics.failures_measured) / 10
}

interface Props {
  readonly metrics: SearchMetrics
  readonly baseline: SearchMetrics | undefined
}

export function TrafficMeasures({ metrics: m, baseline: b }: Props) {
  const { t } = useTranslation()
  const { percent, number, money } = useFormatters()
  const obs = m.measurements
  const missing = t("staff:notMeasured")
  const failures = fraction(m.failed, m.failures_measured)
  const empty = fraction(m.empty, m.searches)
  const four = fraction(m.shortfalls_measured - m.shortfalls, m.shortfalls_measured)
  const model = fraction(obs.model_searches, obs.model_measured)
  const delta = difference(m, b)
  const change =
    delta === null
      ? null
      : delta === 0
        ? t("staff:quality.unchanged")
        : t(delta < 0 ? "staff:quality.lower" : "staff:quality.higher", {
            points: number(Math.abs(delta), 1),
          })
  const measures = [
    [
      t("staff:traffic.failed"),
      failures === null ? missing : percent(failures, 1),
      t("staff:quality.observed", { count: m.failures_measured }),
      change,
    ],
    [
      t("staff:activity.empty"),
      empty === null ? missing : percent(empty, 1),
      t("staff:quality.observed", { count: m.searches }),
    ],
    [
      t("staff:evaluation.fourAvailable"),
      four === null ? missing : percent(four, 1),
      t("staff:quality.observed", { count: m.shortfalls_measured }),
    ],
    [
      t("staff:quality.latency"),
      obs.p50_ms === null || obs.p95_ms === null
        ? missing
        : t("staff:quality.milliseconds", {
            p50: number(obs.p50_ms, 0),
            p95: number(obs.p95_ms, 0),
          }),
      t("staff:quality.latencySample", { count: obs.latency_measured }),
    ],
    [
      t("staff:quality.modelShare"),
      model === null ? missing : percent(model, 1),
      t("staff:quality.observed", { count: obs.model_measured }),
    ],
    [
      t("staff:quality.cost"),
      obs.cost_per_thousand_rub === null ? missing : money(obs.cost_per_thousand_rub, "RUB"),
      t("staff:quality.costSample", { count: obs.cost_measured }),
    ],
  ]
  return (
    <dl className={styles.grid}>
      {measures.map(([label, value, detail, comparison]) => (
        <Card key={label} as="div" className={styles.metric}>
          <dt>{label}</dt>
          <dd>
            <strong>{value}</strong>
            <small>{detail}</small>
            {comparison && (
              <b data-direction={delta === 0 ? "neutral" : (delta ?? 0) < 0 ? "better" : "worse"}>
                {comparison}
              </b>
            )}
          </dd>
        </Card>
      ))}
    </dl>
  )
}
