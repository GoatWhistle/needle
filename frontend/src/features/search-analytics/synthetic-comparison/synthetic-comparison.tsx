import { type SearchMetrics, useSearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure, Icon, ScrollArea } from "@/shared/ui"
import { MeasuredRatio } from "../measured-ratio/measured-ratio"
import { ReportContent } from "../report-content/report-content"
import styles from "./synthetic-comparison.module.css"

const measures = [
  ["failed", "failures_measured", "staff:traffic.failed"],
  ["empty", "searches", "staff:activity.empty"],
  ["shortfalls", "shortfalls_measured", "staff:activity.shortfalls"],
] as const

function TrafficTable({ before, after }: { before: SearchMetrics; after: SearchMetrics }) {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  return (
    <ScrollArea axis="inline" label={t("staff:traffic.title")} className={styles.viewport}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">{t("staff:evaluation.measure")}</th>
            <th scope="col">{t("staff:traffic.before")}</th>
            <th scope="col" data-primary="true">
              {t("staff:traffic.after")}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">{t("staff:activity.searches")}</th>
            <td>{integer(before.searches)}</td>
            <td data-primary="true">{integer(after.searches)}</td>
          </tr>
          {measures.map(([count, total, label]) => (
            <tr key={count}>
              <th scope="row">{t(label)}</th>
              <td>
                <MeasuredRatio share={{ numerator: before[count], denominator: before[total] }} />
              </td>
              <td data-primary="true">
                <MeasuredRatio
                  share={{ numerator: after[count], denominator: after[total] }}
                  tone={
                    before.searches === after.searches &&
                    before[total] === after[total] &&
                    after[total] > 0
                      ? after[count] < before[count]
                        ? "better"
                        : after[count] > before[count]
                          ? "worse"
                          : "neutral"
                      : "neutral"
                  }
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollArea>
  )
}

function ValuePair({ before, after }: { before: string; after: string }) {
  return (
    <strong className={styles.pair}>
      <span>{before}</span>
      <Icon name="arrow-right" size="sm" />
      <span>{after}</span>
    </strong>
  )
}

function CompactTraffic({ before, after }: { before: SearchMetrics; after: SearchMetrics }) {
  const { t } = useTranslation()
  const { integer, number, percent } = useFormatters()
  return (
    <dl className={styles.compact} aria-label={t("staff:traffic.title")}>
      <div>
        <dt>{t("staff:traffic.direction")}</dt>
        <dd>
          <ValuePair before={integer(before.searches)} after={integer(after.searches)} />
        </dd>
      </div>
      {measures.map(([count, total, label]) => {
        const start = before[total] > 0 ? before[count] / before[total] : null
        const end = after[total] > 0 ? after[count] / after[total] : null
        const delta = start !== null && end !== null ? (end - start) * 100 : null
        return (
          <div key={count}>
            <dt>{t(label)}</dt>
            <dd>
              <ValuePair
                before={start === null ? t("staff:notMeasured") : percent(start, 1)}
                after={end === null ? t("staff:notMeasured") : percent(end, 1)}
              />
              {delta !== null && (
                <small>
                  {t("staff:traffic.delta", {
                    value: (delta > 0 ? "+" : "") + number(delta),
                  })}
                </small>
              )}
            </dd>
          </div>
        )
      })}
    </dl>
  )
}

export function SyntheticComparison({ days }: { days: number }) {
  const { t } = useTranslation()
  const baseline = useSearchMetrics({ days, engine: "baseline", synthetic: true })
  const smart = useSearchMetrics({ days, engine: "smart", synthetic: true })
  return (
    <div className={styles.comparison}>
      <Disclosure lazy appearance="row" label={t("staff:traffic.title")}>
        <ReportContent result={baseline}>
          {(before) => (
            <ReportContent result={smart}>
              {(after) => (
                <>
                  <TrafficTable before={before} after={after} />
                  <CompactTraffic before={before} after={after} />
                </>
              )}
            </ReportContent>
          )}
        </ReportContent>
      </Disclosure>
    </div>
  )
}
