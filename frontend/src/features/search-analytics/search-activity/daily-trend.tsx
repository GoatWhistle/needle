import type { SearchMetrics } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure, SectionHeader } from "@/shared/ui"
import { Meter } from "@/shared/ui/data-display/meter/meter"
import styles from "./daily-trend.module.css"

function TrendRows({
  days,
  scale,
}: {
  readonly days: NonNullable<SearchMetrics["daily"]>
  readonly scale: number
}) {
  const { date, integer } = useFormatters()
  const { t } = useTranslation()
  return (
    <ol className={styles.days}>
      {days.map((day) => (
        <li key={day.day}>
          <time dateTime={day.day}>{date(`${day.day}T12:00:00`)}</time>
          <span className={styles.bars} aria-hidden="true">
            <Meter max={scale} value={day.searches} className={styles.total} />
            <Meter max={scale} value={day.failed} className={styles.failed} />
          </span>
          <span className={styles.counts}>
            {t("staff:trend.counts", {
              total: integer(day.searches),
              failed: integer(day.failed),
            })}
          </span>
        </li>
      ))}
    </ol>
  )
}

const minimumTrendDays = 3

export function DailyTrend({ daily }: { readonly daily: SearchMetrics["daily"] }) {
  const { t } = useTranslation()
  if (!daily?.length) return null
  const active = daily.filter((day) => day.searches > 0)
  if (active.length < minimumTrendDays) {
    const scale = Math.max(1, ...active.map((day) => day.searches))
    return (
      <section className={styles.trend} aria-labelledby="daily-trend">
        <SectionHeader id="daily-trend" as="h3" title={t("staff:trend.title")} />
        <p className={styles.legend}>
          {active.length === 0
            ? t("staff:trend.none")
            : t("staff:trend.sparse", { count: active.length })}
        </p>
        {active.length > 0 && (
          <>
            <p className={styles.legend}>{t("staff:trend.legend")}</p>
            <TrendRows days={active} scale={scale} />
          </>
        )}
      </section>
    )
  }
  const latest = daily.slice(-8)
  const earlier = daily.slice(0, -8)
  const scale = Math.max(1, ...daily.map((day) => day.searches))
  return (
    <section className={styles.trend} aria-labelledby="daily-trend">
      <SectionHeader id="daily-trend" as="h3" title={t("staff:trend.title")} />
      <p className={styles.legend}>{t("staff:trend.legend")}</p>
      {earlier.length > 0 && (
        <Disclosure label={t("staff:trend.earlier", { count: earlier.length })} lazy>
          <TrendRows days={earlier} scale={scale} />
        </Disclosure>
      )}
      <TrendRows days={latest} scale={scale} />
    </section>
  )
}
