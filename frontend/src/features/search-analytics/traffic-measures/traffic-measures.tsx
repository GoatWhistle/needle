import type { SearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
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
  readonly days: number
  readonly samplePrefix?: string
  readonly takenAt: number
}

export function TrafficMeasures({
  metrics: m,
  baseline: b,
  days,
  takenAt,
  samplePrefix = "",
}: Props) {
  const { t } = useTranslation()
  const { percent, number, money, date } = useFormatters()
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
  const sample = (count: number) => t("staff:kpi.sample", { count, days, date: date(takenAt) })
  const headline = [
    {
      label: t("staff:traffic.failed"),
      value: failures === null ? missing : percent(failures, 1),
      detail: sample(m.failures_measured),
      change,
    },
    {
      label: t("staff:activity.empty"),
      value: empty === null ? missing : percent(empty, 1),
      detail: sample(m.searches),
    },
    {
      label: t("staff:kpi.enough"),
      value: four === null ? missing : percent(four, 1),
      detail: sample(m.shortfalls_measured),
    },
    {
      label: t("staff:kpi.speed"),
      value:
        obs.p95_ms === null
          ? missing
          : t("staff:kpi.milliseconds", { value: number(obs.p95_ms, 0) }),
      detail: sample(obs.latency_measured),
      change: null,
      note: obs.p50_ms === null ? null : t("staff:kpi.speedNote", { value: number(obs.p50_ms, 0) }),
    },
  ]
  return (
    <div className={styles.measures}>
      <dl className={styles.grid}>
        {headline.map((measure) => (
          <div key={measure.label} className={styles.metric}>
            <dt>{measure.label}</dt>
            <dd>
              <strong>{measure.value}</strong>
              {measure.change && (
                <b data-direction={delta === 0 ? "neutral" : (delta ?? 0) < 0 ? "better" : "worse"}>
                  {measure.change}
                </b>
              )}
              {measure.note && <span>{measure.note}</span>}
              <small>
                {samplePrefix}
                {measure.detail}
              </small>
            </dd>
          </div>
        ))}
      </dl>
      <dl className={styles.secondary}>
        <div>
          <dt>{t("staff:quality.modelShare")}</dt>
          <dd>
            <strong>{model === null ? missing : percent(model, 1)}</strong>
            <small>
              {samplePrefix}
              {t("staff:quality.observed", { count: obs.model_measured })}
            </small>
          </dd>
        </div>
        <div>
          <dt>{t("staff:quality.cost")}</dt>
          <dd>
            <strong>
              {obs.cost_per_thousand_rub === null
                ? missing
                : money(obs.cost_per_thousand_rub, "RUB")}
            </strong>
            <small>
              {samplePrefix}
              {t("staff:quality.costSample", { count: obs.cost_measured })}
            </small>
          </dd>
        </div>
      </dl>
    </div>
  )
}
