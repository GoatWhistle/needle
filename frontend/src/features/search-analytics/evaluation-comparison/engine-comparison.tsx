import type { EvaluationRun } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Button, SectionHeader } from "@/shared/ui"
import styles from "./evaluation-comparison.module.css"
import { EvaluationTable } from "./evaluation-table"
import { RunHeading } from "./run-heading"

interface EngineComparisonProps {
  readonly current: EvaluationRun
  readonly comparison: EvaluationRun
  readonly onOpen: (run: string) => void
}

export function EngineComparison({ current, comparison, onOpen }: EngineComparisonProps) {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  const label = comparison.label ?? integer(comparison.run)
  return (
    <section className={styles.engines} aria-labelledby="engine-comparison-heading">
      <SectionHeader
        id="engine-comparison-heading"
        as="h3"
        title={t("staff:evaluation.comparison.title")}
        description={t("staff:evaluation.comparison.description", {
          current: current.label ?? integer(current.run),
          run: label,
        })}
      />
      <div className={styles.metadata}>
        <RunHeading run={comparison} />
        <Button variant="secondary" icon="compare" onClick={() => onOpen(String(comparison.run))}>
          {t("staff:evaluation.comparison.open", { run: label })}
        </Button>
      </div>
      <EvaluationTable results={comparison.engines} />
    </section>
  )
}
