import { useState } from "react"
import { type MetricsFilters, useSearchMetrics } from "@/entities/search-analytics"
import { useTranslation } from "@/shared/i18n"
import { SectionHeader, Select } from "@/shared/ui"
import { ProposalQueue } from "../proposal-queue/proposal-queue"
import { ReportContent } from "../report-content/report-content"
import { SyntheticComparison } from "../synthetic-comparison/synthetic-comparison"
import { ActivityReport } from "./activity-report"
import styles from "./search-activity.module.css"

const periods = [7, 30, 90] as const

export function SearchActivity() {
  const { t } = useTranslation()
  const [days, setDays] = useState<number>(7)
  const [synthetic, setSynthetic] = useState(false)
  const [engine, setEngine] = useState<MetricsFilters["engine"]>("smart")
  const metrics = useSearchMetrics({ days, synthetic, engine })

  return (
    <section className={styles.section} aria-labelledby="activity-heading">
      <div className={styles.heading}>
        <SectionHeader id="activity-heading" title={t("staff:activity.title")} />
        <div className={styles.filters}>
          <Select
            label={t("staff:filters.source")}
            options={[
              { value: "live", label: t("staff:filters.live") },
              { value: "synthetic", label: t("staff:filters.synthetic") },
            ]}
            value={synthetic ? "synthetic" : "live"}
            onChange={(source) => setSynthetic(source === "synthetic")}
          />
          <Select
            label={t("staff:filters.period")}
            options={periods.map((days) => ({
              value: String(days),
              label: t("staff:filters.days", { count: days }),
            }))}
            value={String(days)}
            onChange={(value) => setDays(Number(value))}
          />
          <Select
            label={t("staff:filters.engine")}
            options={[
              { value: "smart", label: t("staff:engines.smart") },
              { value: "baseline", label: t("staff:engines.baseline") },
            ]}
            value={engine}
            onChange={(value) => setEngine(value === "baseline" ? "baseline" : "smart")}
          />
        </div>
      </div>
      {synthetic && <SyntheticComparison days={days} />}
      <ReportContent result={metrics}>{(data) => <ActivityReport metrics={data} />}</ReportContent>
      {engine === "smart" && (
        <ProposalQueue key={String(synthetic)} synthetic={synthetic} days={days} />
      )}
    </section>
  )
}
