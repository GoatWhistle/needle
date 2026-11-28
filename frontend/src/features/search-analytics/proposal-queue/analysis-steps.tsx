import { useTranslation } from "@/shared/i18n"
import { AnalysisStep } from "./analysis-step"
import styles from "./analysis-steps.module.css"

export function AnalysisSteps({ steps }: { readonly steps: readonly Record<string, unknown>[] }) {
  const { t } = useTranslation()
  if (steps.length === 0) return null
  return (
    <section className={styles.history} aria-labelledby="current-check-heading">
      <strong id="current-check-heading">{t("staff:diagnosis.current")}</strong>
      <ul>
        {steps.map((step) => (
          <AnalysisStep key={[step.query, step.family_id, step.checked_at].join("/")} step={step} />
        ))}
      </ul>
    </section>
  )
}
