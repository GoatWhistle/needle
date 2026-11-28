import { useState } from "react"
import { type EvaluationRun, useEvaluationRuns, useStandMode } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { EmptyState, SectionHeader, Select } from "@/shared/ui"
import { comparisonRun, latestRun } from "../report-content/published-run"
import { ReportContent } from "../report-content/report-content"
import { EngineComparison } from "./engine-comparison"
import styles from "./evaluation-comparison.module.css"
import { EvaluationTable } from "./evaluation-table"
import { RunHeading } from "./run-heading"

interface PublishedComparisonProps {
  readonly runs: readonly EvaluationRun[]
}

function PublishedComparison({ runs }: PublishedComparisonProps) {
  const { t } = useTranslation()
  const { date, integer } = useFormatters()
  const [selectedRun, setSelectedRun] = useState<string>()
  const stand = useStandMode()
  const current =
    runs.find((entry) => String(entry.run) === selectedRun) ?? latestRun(runs, stand.data)

  if (!current) {
    return <EmptyState icon="empty" title={t("staff:evaluation.noRuns")} />
  }
  const comparison = comparisonRun(runs, current)

  return (
    <div className={styles.comparison}>
      <div className={styles.metadata}>
        <RunHeading run={current} />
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
      {comparison ? (
        <EngineComparison current={current} comparison={comparison} onOpen={setSelectedRun} />
      ) : null}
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
