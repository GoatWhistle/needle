import { useState } from "react"
import { type MetricsFilters, useSearchMetrics } from "@/entities/search-analytics"
import { useTranslation } from "@/shared/i18n"
import { SectionHeader, Select } from "@/shared/ui"
import { EvaluationComparison } from "../evaluation-comparison/evaluation-comparison"
import { FrozenLead } from "../frozen-lead/frozen-lead"
import { ProposalQueue } from "../proposal-queue/proposal-queue"
import { ReportContent } from "../report-content/report-content"
import { SyntheticComparison } from "../synthetic-comparison/synthetic-comparison"
import { ActivityReport } from "./activity-report"
import styles from "./search-activity.module.css"

const periods = [7, 30, 90] as const

export function SearchActivity({ section = "" }: { readonly section?: string }) {
  const { t } = useTranslation()
  const [days, setDays] = useState<number>(7)
  const synthetic = true
  const [engine, setEngine] = useState<MetricsFilters["engine"]>("smart")
  const isOverview = section === ""
  const isAnalyst = section === "#staff-analyst"
  const metrics = useSearchMetrics({ days, synthetic, engine }, isOverview, false)

  return (
    <div className={styles.section}>
      <div hidden={section === "#staff-benchmarks"}>
        <div className={styles.heading}>
          <SectionHeader
            id="activity-heading"
            title={t(isOverview ? "staff:activity.title" : "staff:analysisScope")}
          />
          <div className={styles.filters}>
            <Select
              label={t("staff:filters.period")}
              options={periods.map((days) => ({
                value: String(days),
                label: t("staff:filters.days", { count: days }),
              }))}
              value={String(days)}
              onChange={(value) => setDays(Number(value))}
            />
            {isOverview && (
              <Select
                label={t("staff:filters.engine")}
                options={[
                  { value: "smart", label: t("staff:engines.smart") },
                  { value: "baseline", label: t("staff:engines.baseline") },
                ]}
                value={engine}
                onChange={(value) => setEngine(value === "baseline" ? "baseline" : "smart")}
              />
            )}
          </div>
        </div>
      </div>
      {isOverview && (
        <ReportContent result={metrics}>
          {(data) => (
            <ActivityReport
              filters={{ days, synthetic, engine }}
              metrics={data}
              takenAt={metrics.dataUpdatedAt}
              comparison={<SyntheticComparison days={days} />}
            />
          )}
        </ReportContent>
      )}
      {isOverview && (
        <div className={styles.cohorts}>
          <FrozenLead />
          <aside className={styles.sample} aria-labelledby="traffic-source">
            <SectionHeader id="traffic-source" title={t("staff:quality.syntheticSample")} />
            <p>{t("staff:quality.syntheticMethod")}</p>
            <ReportContent result={metrics}>
              {(data) => (
                <p>
                  {t("staff:quality.volume", {
                    count: data.searches,
                    days,
                    engine: t(`staff:engines.${engine}`),
                  })}
                  <strong>
                    {t("staff:quality.demandCount", { count: data.measurements.absent_searches })}
                  </strong>
                </p>
              )}
            </ReportContent>
          </aside>
        </div>
      )}
      {isAnalyst && <ProposalQueue key={days} synthetic={synthetic} days={days} />}
      {section === "#staff-benchmarks" && <EvaluationComparison />}
    </div>
  )
}
