import { useTranslation } from "@/shared/i18n"
import { StatusBadge } from "@/shared/ui"
import styles from "./proposal-queue.module.css"
import { Telemetry } from "./telemetry"

export const modeLabels = {
  live: "staff:diagnosis.live",
  cached: "staff:diagnosis.cached",
  rules: "staff:diagnosis.rules",
  unknown: "staff:diagnosis.unknown",
} as const

const reasons = {
  timeout: "staff:diagnosis.timeout",
  ungrounded: "staff:diagnosis.ungrounded",
  provider_failure: "staff:diagnosis.failure",
  cache_miss: "staff:diagnosis.cacheMiss",
} as const

export function record(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {}
}

export function diagnosisMode(step: Record<string, unknown>): keyof typeof modeLabels {
  if (step.mode === "live" || step.mode === "cached" || step.mode === "rules") return step.mode
  if (step.source === "observed_reformulation" || step.source === "rules") return "rules"
  if (step.source === "model" && typeof step.cached === "boolean")
    return step.cached ? "cached" : "live"
  return "unknown"
}

export function Diagnosis({ value }: { value: unknown }) {
  const { t } = useTranslation()
  const step = record(value)
  const mode = diagnosisMode(step)
  const reason = reasons[step.reason as keyof typeof reasons]
  return (
    <div className={styles.diagnosis}>
      <div className={styles.source}>
        <StatusBadge>{t(modeLabels[mode])}</StatusBadge>
        {mode === "rules" && step.cached === true && (
          <span>{t("staff:diagnosis.cachedAttempt")}</span>
        )}
      </div>
      {reason && <p>{t(reason)}</p>}
      <Telemetry step={step} />
    </div>
  )
}
