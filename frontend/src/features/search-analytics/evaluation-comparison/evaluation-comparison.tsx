import { useState } from "react"
import { type EvaluationRun, useEvaluationRuns, useStandMode } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { EmptyState, SectionHeader, Select } from "@/shared/ui"
import { latestRun } from "../report-content/published-run"
import { ReportContent } from "../report-content/report-content"
import styles from "./evaluation-comparison.module.css"
import { EvaluationTable } from "./evaluation-table"

interface PublishedComparisonProps {
  readonly runs: readonly EvaluationRun[]
}

function PublishedComparison({ runs }: PublishedComparisonProps) {
  const { t } = useTranslation()
  const { date, dateTime, integer } = useFormatters()
  const [selectedRun, setSelectedRun] = useState<string>()
  const stand = useStandMode()
  const current =
    runs.find((entry) => String(entry.run) === selectedRun) ?? latestRun(runs, stand.data)

  if (!current) {
    return <EmptyState icon="empty" title={t("staff:evaluation.noRuns")} />
  }

  return (
    <div className={styles.comparison}>
      <div className={styles.metadata}>
        <div className={styles.run}>
          <p>
            {t("staff:evaluation.runCompleted", {
              run: current.label ?? integer(current.run),
              date: dateTime(current.completed_at),
            })}
          </p>
          <p>
            {t("staff:evaluation.sample", {
              count: current.engines.find((item) => item.engine === "smart")?.observed ?? 0,
            })}
          </p>
          {current.mode && <p>{t(`staff:evaluation.mode.${current.mode}`)}</p>}
        </div>
        {runs.length > 1 ? (
          <Select
            label={t("staff:evaluation.runPicker")}
            options={runs.map((entry) => ({
              value: String(entry.run),
              label: t("staff:evaluation.runCompleted", {
                run: entry.label ?? integer(entry.run),
                date: date(entry.completed_at),
              }),
            }))}
            value={String(current.run)}
            onChange={setSelectedRun}
          />
        ) : null}
      </div>
      <EvaluationTable results={current.engines} />
    </div>
  )
}

export function EvaluationComparison() {
  const { t } = useTranslation()
  const reports = useEvaluationRuns()

  return (
    <section
      id="evaluation-report"
      tabIndex={-1}
      className={styles.comparison}
      aria-labelledby="evaluation-heading"
    >
      <SectionHeader id="evaluation-heading" title={t("staff:publishedResults")} />
      <ReportContent result={reports}>
        {(runs) => <PublishedComparison runs={runs} />}
      </ReportContent>
    </section>
  )
}
