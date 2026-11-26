import { useState } from "react"
import { type EvaluationRun, useEvaluationRuns } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { EmptyState, SectionHeader, Select } from "@/shared/ui"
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
  const current = runs.find((entry) => String(entry.run) === selectedRun) ?? runs[0]

  if (!current) {
    return <EmptyState icon="empty" title={t("staff:evaluation.noRuns")} />
  }

  return (
    <div className={styles.comparison}>
      <div className={styles.metadata}>
        <div className={styles.run}>
          <p>
            {t("staff:evaluation.runCompleted", {
              run: integer(current.run),
              date: dateTime(current.completed_at),
            })}
          </p>
          {current.model ? <bdi>{current.model}</bdi> : null}
        </div>
        {runs.length > 1 ? (
          <Select
            label={t("staff:evaluation.runPicker")}
            options={runs.map((entry) => ({
              value: String(entry.run),
              label: t("staff:evaluation.runCompleted", {
                run: integer(entry.run),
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
      id="staff-benchmarks"
      tabIndex={-1}
      className={styles.comparison}
      aria-labelledby="evaluation-heading"
    >
      <SectionHeader
        id="evaluation-heading"
        title={t("staff:evaluation.title")}
        description={t("staff:evaluation.description")}
      />
      <ReportContent result={reports}>
        {(runs) => <PublishedComparison runs={runs} />}
      </ReportContent>
    </section>
  )
}
