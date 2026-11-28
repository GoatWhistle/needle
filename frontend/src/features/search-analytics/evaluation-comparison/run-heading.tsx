import type { EvaluationRun } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import styles from "./evaluation-comparison.module.css"

interface RunHeadingProps {
  readonly run: EvaluationRun
}

export function RunHeading({ run }: RunHeadingProps) {
  const { t } = useTranslation()
  const { dateTime, integer } = useFormatters()
  return (
    <div className={styles.run}>
      <p>
        {t("staff:evaluation.runCompleted", {
          run: run.label ?? integer(run.run),
          date: dateTime(run.completed_at),
        })}
      </p>
      <p>
        {t("staff:evaluation.sample", {
          count: run.engines.find((item) => item.engine === "smart")?.observed ?? 0,
        })}
      </p>
      {run.mode && <p>{t(`staff:evaluation.mode.${run.mode}`)}</p>}
    </div>
  )
}
