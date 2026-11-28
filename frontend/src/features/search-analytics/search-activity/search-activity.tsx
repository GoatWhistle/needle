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
  const [synthetic, setSynthetic] = useState(true)
  const [engine, setEngine] = useState<MetricsFilters["engine"]>("smart")
  const metrics = useSearchMetrics({ days, synthetic, engine })

  return (
    <div className={styles.section}>
      <div hidden={section === "#staff-benchmarks"}>
        <div className={styles.heading}>
          <SectionHeader
            id="activity-heading"
            title={t(section === "#staff-analyst" ? "staff:analysisScope" : "staff:activity.title")}
          />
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
            {section !== "#staff-analyst" && (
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
      {section === "" && (
        <ReportContent result={metrics}>
          {(data) => (
            <ActivityReport
              filters={{ days, synthetic, engine }}
              metrics={data}
              takenAt={metrics.dataUpdatedAt}
              comparison={synthetic && <SyntheticComparison days={days} />}
            />
          )}
        </ReportContent>
      )}
      {section === "" && (
        <div className={styles.cohorts}>
          <FrozenLead />
          <aside className={styles.sample} aria-labelledby="traffic-source">
            <SectionHeader
              id="traffic-source"
              title={t(synthetic ? "staff:quality.syntheticSample" : "staff:quality.visitorSample")}
            />
            <p>{t(synthetic ? "staff:quality.syntheticMethod" : "staff:quality.visitorMethod")}</p>
            <ReportContent result={metrics}>
              {(data) => (
                <p>
                  {t("staff:quality.volume", {
                    count: data.searches,
                    days,
                    engine: t(`staff:engines.${engine}`),
                  })}
                  {synthetic && (
                    <strong>
                      {t("staff:quality.demandCount", { count: data.measurements.absent_searches })}
                    </strong>
                  )}
                </p>
              )}
            </ReportContent>
          </aside>
        </div>
      )}
      <div hidden={section !== "#staff-analyst"}>
        <ProposalQueue key={`${synthetic}/${days}`} synthetic={synthetic} days={days} />
      </div>
      {section === "#staff-benchmarks" && <EvaluationComparison />}
    </div>
  )
}
