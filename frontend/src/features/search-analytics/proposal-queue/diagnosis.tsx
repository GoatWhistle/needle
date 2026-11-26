import { useTranslation } from "@/shared/i18n"
import { Disclosure, Icon, StatusBadge } from "@/shared/ui"
import { ProposalEvidence } from "./proposal-evidence"
import styles from "./proposal-queue.module.css"

const modes = {
  live: "staff:diagnosis.live",
  cached: "staff:diagnosis.cached",
  rules: "staff:diagnosis.rules",
  unknown: "staff:diagnosis.unknown",
} as const

const verdicts = {
  selected: "staff:proof.selected",
  passed: "staff:proof.passed",
  rejected: "staff:diagnosis.rejected",
} as const

const reasons = {
  timeout: "staff:diagnosis.timeout",
  ungrounded: "staff:diagnosis.ungrounded",
  provider_failure: "staff:diagnosis.failure",
  cache_miss: "staff:diagnosis.cacheMiss",
} as const

function record(value: unknown): Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {}
}

function diagnosisMode(step: Record<string, unknown>): keyof typeof modes {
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
        <StatusBadge>{t(modes[mode])}</StatusBadge>
        {typeof step.model === "string" && <bdi>{step.model}</bdi>}
        {mode === "rules" && step.cached === true && (
          <span>{t("staff:diagnosis.cachedAttempt")}</span>
        )}
      </div>
      {reason && <p>{t(reason)}</p>}
      <div className={styles.usage}>
        {typeof step.model_calls === "number" && (
          <span>{t("staff:diagnosis.calls", { count: step.model_calls })}</span>
        )}
        {typeof step.input_tokens === "number" && (
          <span>{t("staff:diagnosis.input", { count: step.input_tokens })}</span>
        )}
        {typeof step.output_tokens === "number" && (
          <span>{t("staff:diagnosis.output", { count: step.output_tokens })}</span>
        )}
        {typeof step.cost_rub === "number" && (
          <span>
            {t("staff:proof.cost", {
              value: step.cost_rub,
              formatParams: { value: { maximumFractionDigits: 4 } },
            })}
          </span>
        )}
        {typeof step.task_ms === "number" && (
          <span>
            {t("staff:diagnosis.seconds", {
              seconds: step.task_ms / 1000,
              formatParams: { seconds: { maximumFractionDigits: 2 } },
            })}
          </span>
        )}
      </div>
    </div>
  )
}

export function AnalysisSteps({ steps }: { steps: readonly Record<string, unknown>[] }) {
  const { t } = useTranslation()
  if (steps.length === 0) return null
  return (
    <section className={styles.current} aria-labelledby="current-check-heading">
      <strong id="current-check-heading">{t("staff:diagnosis.current")}</strong>
      <ul>
        {steps.map((step) => (
          <li key={[step.query, step.family_id, step.checked_at].join("/")}>
            <div className={styles.outcome}>
              {typeof step.query === "string" && (
                <strong>
                  <bdi>
                    {typeof step.target_name === "string" ? (
                      <>
                        {step.query} <Icon name="arrow-right" size="sm" /> {step.target_name}
                      </>
                    ) : (
                      step.query
                    )}
                  </bdi>
                </strong>
              )}
              {typeof step.verified === "boolean" && (
                <StatusBadge tone={step.verified ? "success" : "warning"}>
                  {t(step.verified ? "staff:diagnosis.verified" : "staff:diagnosis.rejected")}
                </StatusBadge>
              )}
            </div>
            {typeof step.verdict === "string" && step.verdict in verdicts && (
              <span>{t(verdicts[step.verdict as keyof typeof verdicts])}</span>
            )}
            <Diagnosis value={step} />
            {step.evidence &&
            typeof step.evidence === "object" &&
            "sample_size" in step.evidence &&
            typeof step.evidence.sample_size === "number" ? (
              <Disclosure
                lazy
                label={t("staff:proposals.sample", { count: step.evidence.sample_size })}
              >
                <ProposalEvidence evidence={record(step.evidence)} />
              </Disclosure>
            ) : null}
          </li>
        ))}
      </ul>
    </section>
  )
}
